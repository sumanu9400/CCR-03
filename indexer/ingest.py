"""
indexer/ingest.py  — ONE-VECTOR-PER-SECTION (Fast, practical for CPU)
------------------------------------------------------------------------
Strategy: Index one embedding per section using the first 512 chars.
This gives 23,528 vectors (vs 101k chunks), indexes in ~15 mins on CPU,
and the Streamlit app works immediately.

For production with GPU: switch STRATEGY = "chunked" to re-enable chunking.
"""

import os
import json
import uuid
import time
import logging
from pathlib import Path
from dotenv import load_dotenv
from tqdm import tqdm
from sentence_transformers import SentenceTransformer
from pinecone import Pinecone, ServerlessSpec

load_dotenv()

# ── Logging ───────────────────────────────────────────────────────────────────
Path("logs").mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    handlers=[
        logging.FileHandler("logs/ingest.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger(__name__)

# ── Config ────────────────────────────────────────────────────────────────────
EXTRACTED_FILE  = Path("data/extracted_sections.jsonl")
CHECKPOINT_FILE = Path("logs/indexed_ids.txt")
COLLECTION_NAME = "ccr-regulations"
EMBED_MODEL     = "all-MiniLM-L6-v2"
EMBED_DIM       = 384
ENCODE_BATCH    = 512    # sections per encoding batch
UPSERT_BATCH    = 100    # vectors per Pinecone upsert
MAX_RETRIES     = 3
MAX_CONTENT_LEN = 800    # chars to embed per section (fast + effective)


# ── Pinecone helpers ──────────────────────────────────────────────────────────
def get_index():
    api_key = os.getenv("PINECONE_API_KEY")
    if not api_key:
        raise EnvironmentError("PINECONE_API_KEY not set.")
    pc = Pinecone(api_key=api_key)
    existing = [i.name for i in pc.list_indexes()]
    if COLLECTION_NAME not in existing:
        log.info(f"Creating Pinecone index: {COLLECTION_NAME}")
        pc.create_index(
            name=COLLECTION_NAME,
            dimension=EMBED_DIM,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1")
        )
        while not pc.describe_index(COLLECTION_NAME).status["ready"]:
            time.sleep(2)
    return pc.Index(COLLECTION_NAME)


def load_checkpoint() -> set:
    if CHECKPOINT_FILE.exists():
        return set(CHECKPOINT_FILE.read_text(encoding="utf-8").splitlines())
    return set()


def save_checkpoint(ids: list[str]):
    with open(CHECKPOINT_FILE, "a", encoding="utf-8") as f:
        f.write("\n".join(ids) + "\n")


def upsert_with_retry(index, vectors: list, attempt: int = 0):
    try:
        index.upsert(vectors=vectors)
    except Exception as e:
        if attempt < MAX_RETRIES:
            wait = 2 ** attempt
            log.warning(f"Upsert failed (attempt {attempt+1}): {e} — retry in {wait}s")
            time.sleep(wait)
            upsert_with_retry(index, vectors, attempt + 1)
        else:
            log.error(f"Upsert permanently failed: {e}")


# ── Main ──────────────────────────────────────────────────────────────────────
def run():
    if not EXTRACTED_FILE.exists():
        log.error(f"Not found: {EXTRACTED_FILE}")
        return

    log.info("Loading embedding model...")
    model = SentenceTransformer(EMBED_MODEL)

    log.info("Connecting to Pinecone...")
    index = get_index()

    indexed_ids = load_checkpoint()
    log.info(f"Resuming: {len(indexed_ids)} sections already indexed.")

    # ── Load all sections ─────────────────────────────────────────────────────
    sections = []
    with open(EXTRACTED_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                sec = json.loads(line)
                if sec.get("citation") and sec.get("content_markdown"):
                    sections.append(sec)
            except json.JSONDecodeError:
                continue

    log.info(f"Valid sections: {len(sections)}")

    # ── Filter already-indexed ────────────────────────────────────────────────
    to_index = [
        s for s in sections
        if str(uuid.uuid5(uuid.NAMESPACE_DNS, s["citation"])) not in indexed_ids
    ]
    log.info(f"Sections to index: {len(to_index)} (skipping {len(indexed_ids)} done)")

    if not to_index:
        log.info("All sections already indexed. Done.")
        stats = index.describe_index_stats()
        log.info(f"Total vectors in Pinecone: {stats['total_vector_count']}")
        return

    # ── Batch encode + upsert ─────────────────────────────────────────────────
    indexed_count = 0
    upsert_buffer = []

    for batch_start in tqdm(range(0, len(to_index), ENCODE_BATCH), desc="Indexing"):
        batch = to_index[batch_start : batch_start + ENCODE_BATCH]

        # Build embed texts: citation + title + first 800 chars of content
        texts = [
            f"{s.get('citation','')} {s.get('title','')}\n{s.get('content_markdown','')[:MAX_CONTENT_LEN]}"
            for s in batch
        ]

        # Encode entire batch at once
        embeddings = model.encode(
            texts,
            batch_size=ENCODE_BATCH,
            show_progress_bar=False,
            normalize_embeddings=True
        )

        for sec, emb in zip(batch, embeddings):
            vid = str(uuid.uuid5(uuid.NAMESPACE_DNS, sec["citation"]))
            upsert_buffer.append({
                "id":     vid,
                "values": emb.tolist(),
                "metadata": {
                    "citation":       sec.get("citation", ""),
                    "title":          sec.get("title", ""),
                    "section_number": sec.get("section_number", ""),
                    "source_url":     sec.get("source_url", sec.get("citation", "")),
                    "content":        sec.get("content_markdown", "")[:800]
                }
            })

            if len(upsert_buffer) >= UPSERT_BATCH:
                upsert_with_retry(index, upsert_buffer)
                save_checkpoint([v["id"] for v in upsert_buffer])
                indexed_count += len(upsert_buffer)
                upsert_buffer = []

        if indexed_count % 2000 == 0 and indexed_count > 0:
            log.info(f"  ✓ {indexed_count} sections indexed so far...")

    # Flush remainder
    if upsert_buffer:
        upsert_with_retry(index, upsert_buffer)
        save_checkpoint([v["id"] for v in upsert_buffer])
        indexed_count += len(upsert_buffer)

    stats = index.describe_index_stats()
    log.info("=" * 60)
    log.info("INGESTION COMPLETE")
    log.info(f"Sections indexed this run : {indexed_count}")
    log.info(f"Total vectors in Pinecone : {stats['total_vector_count']}")
    log.info("=" * 60)


if __name__ == "__main__":
    run()
