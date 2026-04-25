"""
indexer.py — Qdrant Vector DB Indexer

Reads sections.jsonl → chunks → embeds → upserts into Qdrant collection.

Usage:
    python vector_db/indexer.py
    python vector_db/indexer.py --reset   # drop and recreate collection
"""

import argparse
import json
import logging
import os
import sys
import uuid
from pathlib import Path

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, MofNCompleteColumn
from tqdm import tqdm

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from vector_db.embedder import CCREmbedder

logger = logging.getLogger("ccr.indexer")
console = Console()

COLLECTION_NAME = "ccr_sections"
QDRANT_MODE = os.getenv("QDRANT_MODE", "memory")
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")


def get_qdrant_client():
    """Create Qdrant client — Docker or in-memory."""
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, VectorParams

    if QDRANT_MODE == "memory":
        console.print("[yellow][!] Using Qdrant IN-MEMORY mode (data lost on restart)[/yellow]")
        client = QdrantClient(":memory:")
    else:
        console.print(f"[cyan][DOCKER] Connecting to Qdrant Docker: {QDRANT_URL}[/cyan]")
        client = QdrantClient(url=QDRANT_URL, api_key=os.getenv("QDRANT_API_KEY") or None)

    return client


def create_collection(client, embedding_dim: int, reset: bool = False):
    """Create Qdrant collection if it doesn't exist."""
    from qdrant_client.models import Distance, VectorParams

    existing = [c.name for c in client.get_collections().collections]

    if COLLECTION_NAME in existing:
        if reset:
            console.print(f"[yellow][DROP] Dropping existing collection '{COLLECTION_NAME}'...[/yellow]")
            client.delete_collection(COLLECTION_NAME)
        else:
            console.print(f"[green][OK] Collection '{COLLECTION_NAME}' already exists.[/green]")
            return

    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=embedding_dim, distance=Distance.COSINE),
    )
    console.print(f"[green][CREATED] Created collection '{COLLECTION_NAME}' (dim={embedding_dim})[/green]")


def get_already_indexed(client) -> set:
    """Get set of chunk_ids already in Qdrant (for resume support)."""
    try:
        indexed = set()
        offset = None
        while True:
            results, offset = client.scroll(
                collection_name=COLLECTION_NAME,
                limit=1000,
                with_payload=["chunk_id"],
                with_vectors=False,
                offset=offset,
            )
            for point in results:
                cid = point.payload.get("chunk_id", "")
                if cid:
                    indexed.add(cid)
            if offset is None:
                break
        return indexed
    except Exception:
        return set()


def upsert_batch(client, batch: list[dict]):
    """Upsert a batch of chunk dicts into Qdrant."""
    from qdrant_client.models import PointStruct

    points = []
    for chunk in batch:
        # Idempotent upserts per user specification
        source_url = chunk["metadata"]["source_url"]
        section_number = chunk["metadata"]["section_number"]
        base_id = f"{section_number}_{hash(source_url)}_{chunk['chunk_index']}"
        point_id = str(uuid.uuid5(uuid.NAMESPACE_URL, base_id))
        payload = {
            "chunk_id": chunk["chunk_id"],
            "chunk_index": chunk["chunk_index"],
            "total_chunks": chunk["total_chunks"],
            "text": chunk["text"],
            **chunk["metadata"],
        }
        points.append(
            PointStruct(
                id=point_id,
                vector=chunk["embedding"],
                payload=payload,
            )
        )

    client.upsert(collection_name=COLLECTION_NAME, points=points)


def run_indexing(reset: bool = False, batch_size: int = 50):
    """Full indexing pipeline."""
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass

    sections_file = ROOT / "data" / "sections.jsonl"
    if not sections_file.exists():
        console.print("[red][ERROR] sections.jsonl not found. Run the crawler first.[/red]")
        return

    console.print(f"\n[bold cyan]- CCR Vector Indexer[/bold cyan]")
    console.print(f"   Mode     : {os.getenv('QDRANT_MODE', 'memory')}")
    console.print(f"   File     : {sections_file}")

    # Initialize embedder
    embedder = CCREmbedder()
    total_sections = embedder.get_section_count(sections_file)
    console.print(f"   Sections : {total_sections}\n")

    # Initialize Qdrant
    client = get_qdrant_client()
    create_collection(client, embedder.embedding_dim, reset=reset)

    # Get already-indexed chunks (resume support)
    already_indexed = get_already_indexed(client)
    console.print(f"   Already indexed chunks: {len(already_indexed)}")

    total_chunks = 0
    skipped_chunks = 0
    batch = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Indexing sections...", total=total_sections)

        for section in embedder.stream_sections(sections_file):
            chunks = embedder.process_section(section)

            for chunk in chunks:
                if chunk["chunk_id"] in already_indexed:
                    skipped_chunks += 1
                    continue
                batch.append(chunk)

                if len(batch) >= batch_size:
                    upsert_batch(client, batch)
                    total_chunks += len(batch)
                    batch = []

            progress.advance(task)

        # Flush remaining
        if batch:
            upsert_batch(client, batch)
            total_chunks += len(batch)

    # Get collection info
    info = client.get_collection(COLLECTION_NAME)
    console.print(f"\n[bold green][DONE] Indexing Complete![/bold green]")
    console.print(f"   Total chunks indexed  : {total_chunks}")
    console.print(f"   Skipped (already done): {skipped_chunks}")
    console.print(f"   Qdrant points count   : {info.points_count}")

    # Save client reference for reuse (Docker mode)
    return client


def main():
    parser = argparse.ArgumentParser(description="CCR Vector DB Indexer")
    parser.add_argument("--reset", action="store_true", help="Drop and recreate collection")
    parser.add_argument("--batch-size", type=int, default=50)
    args = parser.parse_args()

    run_indexing(reset=args.reset, batch_size=args.batch_size)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
