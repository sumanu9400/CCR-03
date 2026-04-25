"""
query_engine.py — Qdrant Vector Search for CCR Compliance

Provides semantic search over indexed CCR sections.
"""

import logging
import os
from pathlib import Path
from typing import Optional

logger = logging.getLogger("ccr.query")

ROOT = Path(__file__).parent.parent
COLLECTION_NAME = "ccr_sections"


class CCRQueryEngine:
    """
    Handles embedding queries and retrieving top-K relevant CCR chunks.
    Supports optional title-level filtering.
    """

    def __init__(self):
        self._client = None
        self._embedder = None

    def _get_client(self):
        if self._client is None:
            from qdrant_client import QdrantClient
            mode = os.getenv("QDRANT_MODE", "memory")
            if mode == "memory":
                # For in-memory mode, client must be shared (passed in from indexer)
                raise RuntimeError(
                    "In-memory Qdrant requires a shared client instance. "
                    "Use CCRQueryEngine.from_client(client) instead."
                )
            url = os.getenv("QDRANT_URL", "http://localhost:6333")
            self._client = QdrantClient(url=url, api_key=os.getenv("QDRANT_API_KEY") or None)
        return self._client

    @classmethod
    def from_client(cls, client) -> "CCRQueryEngine":
        """Create engine from existing Qdrant client (needed for in-memory mode)."""
        engine = cls()
        engine._client = client
        return engine

    def _get_embedder(self):
        if self._embedder is None:
            from vector_db.embedder import CCREmbedder
            self._embedder = CCREmbedder()
        return self._embedder

    def search(
        self,
        query: str,
        k: int = 5,
        title_filter: Optional[str] = None,
        score_threshold: float = 0.0,
    ) -> list[dict]:
        """
        Semantic search over CCR sections.

        Args:
            query: Natural language query
            k: Number of results to return
            title_filter: Optional title number string to restrict search (e.g., "17")
            score_threshold: Minimum similarity score

        Returns:
            List of result dicts with text, score, and metadata
        """
        from qdrant_client.models import Filter, FieldCondition, MatchValue

        embedder = self._get_embedder()
        client = self._client or self._get_client()

        # Embed query
        query_vector = embedder.embed_texts([query])[0].tolist()

        # Build filter
        query_filter = None
        if title_filter:
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="title_number",
                        match=MatchValue(value=str(title_filter)),
                    )
                ]
            )

        # Search
        results = client.search(
            collection_name=COLLECTION_NAME,
            query_vector=query_vector,
            limit=k,
            query_filter=query_filter,
            score_threshold=score_threshold,
            with_payload=True,
        )

        formatted = []
        for hit in results:
            formatted.append({
                "score": round(hit.score, 4),
                "text": hit.payload.get("text", ""),
                "citation": hit.payload.get("citation", ""),
                "section_number": hit.payload.get("section_number", ""),
                "section_heading": hit.payload.get("section_heading", ""),
                "title_number": hit.payload.get("title_number", ""),
                "title_name": hit.payload.get("title_name", ""),
                "chapter": hit.payload.get("chapter", ""),
                "source_url": hit.payload.get("source_url", ""),
                "breadcrumb_path": hit.payload.get("breadcrumb_path", ""),
            })

        logger.info(f"Query '{query[:50]}...' → {len(formatted)} results")
        return formatted

    def collection_stats(self) -> dict:
        """Return collection statistics."""
        try:
            client = self._client or self._get_client()
            info = client.get_collection(COLLECTION_NAME)
            return {
                "collection": COLLECTION_NAME,
                "points_count": info.points_count,
                "status": str(info.status),
            }
        except Exception as e:
            return {"error": str(e)}
