import json
import logging
from pathlib import Path
from tqdm import tqdm
from qdrant_client import QdrantClient
from qdrant_client.http import models
from sentence_transformers import SentenceTransformer
import uuid

# --- Configuration ---
DATA_DIR = Path("data")
EXTRACTED_FILE = DATA_DIR / "extracted_sections.jsonl"
QDRANT_PATH = DATA_DIR / "qdrant_db"
COLLECTION_NAME = "ccr_regulations"

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CCRIndexer:
    def __init__(self, model_name="all-MiniLM-L6-v2"):
        self.client = QdrantClient(path=str(QDRANT_PATH))
        self.model = SentenceTransformer(model_name)
        self._ensure_collection()

    def _ensure_collection(self):
        collections = self.client.get_collections().collections
        exists = any(c.name == COLLECTION_NAME for c in collections)
        
        if not exists:
            logger.info(f"Creating collection: {COLLECTION_NAME}")
            self.client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=models.VectorParams(
                    size=384, # MiniLM-L6-v2 size
                    distance=models.Distance.COSINE
                )
            )

    def generate_id(self, citation):
        # Deterministic ID for idempotency
        return str(uuid.uuid5(uuid.NAMESPACE_DNS, citation))

    def index_sections(self, limit=None):
        if not EXTRACTED_FILE.exists():
            logger.error(f"File not found: {EXTRACTED_FILE}")
            return

        sections = []
        with open(EXTRACTED_FILE, "r", encoding="utf-8") as f:
            for i, line in enumerate(f):
                if limit and i >= limit: break
                sections.append(json.loads(line))

        logger.info(f"Indexing {len(sections)} sections...")
        
        for section in tqdm(sections):
            text_to_embed = f"{section['citation']} - {section['title']}\n\n{section['content_markdown']}"
            vector = self.model.encode(text_to_embed).tolist()
            
            point_id = self.generate_id(section['citation'])
            
            self.client.upsert(
                collection_name=COLLECTION_NAME,
                points=[
                    models.PointStruct(
                        id=point_id,
                        vector=vector,
                        payload=section
                    )
                ]
            )
        
        logger.info("Indexing complete.")

if __name__ == "__main__":
    indexer = CCRIndexer()
    indexer.index_sections()
