"""
agent/retrieve.py
-----------------
Pinecone semantic retriever for the CCR RAG system.
Returns structured results with score, metadata, and content.
"""

import os
import logging
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from pinecone import Pinecone

load_dotenv()

log = logging.getLogger(__name__)

COLLECTION_NAME = "ccr-regulations"
EMBED_MODEL     = "all-MiniLM-L6-v2"

class CCRRetriever:
    def __init__(self, top_k: int = 10):
        api_key = os.getenv("PINECONE_API_KEY")
        if not api_key:
            raise EnvironmentError("PINECONE_API_KEY not found.")
        
        self.top_k = top_k
        self.model = SentenceTransformer(EMBED_MODEL)
        pc = Pinecone(api_key=api_key)
        self.index = pc.Index(COLLECTION_NAME)
        log.info("CCRRetriever initialized.")

    def retrieve(self, query: str) -> list[dict]:
        """Embed query, search Pinecone, return structured results."""
        if not query.strip():
            return []

        log.info(f"Retrieving for: {query!r}")
        vector = self.model.encode(query, normalize_embeddings=True).tolist()

        try:
            response = self.index.query(
                vector=vector,
                top_k=self.top_k,
                include_metadata=True
            )
        except Exception as e:
            log.error(f"Pinecone query failed: {e}")
            return []

        results = []
        for match in response.get("matches", []):
            meta = match.get("metadata", {})
            results.append({
                "score":          round(match.get("score", 0.0), 4),
                "citation":       meta.get("citation", "N/A"),
                "title":          meta.get("title", "N/A"),
                "section_number": meta.get("section_number", "N/A"),
                "chunk_id":       meta.get("chunk_id", 0),
                "source_url":     meta.get("source_url", ""),
                "content":        meta.get("content", "")
            })

        log.info(f"Retrieved {len(results)} chunks.")
        return results


# ── Quick CLI test ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    import json
    retriever = CCRRetriever(top_k=5)
    results = retriever.retrieve("What CCR sections apply to a restaurant?")
    print(json.dumps(results, indent=2))
