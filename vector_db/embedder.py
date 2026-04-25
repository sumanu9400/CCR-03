"""
embedder.py — Text Chunker and Sentence-Transformer Embedder

Pipeline:
  JSONL sections → chunks (500-800 tokens, 100-token overlap) → embeddings
"""

import json
import logging
from pathlib import Path
from typing import Generator

import numpy as np
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

logger = logging.getLogger("ccr.embedder")

ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"
SECTIONS_FILE = DATA_DIR / "sections.jsonl"

# Model config
MODEL_NAME = "all-MiniLM-L6-v2"
CHUNK_SIZE = 600       # target tokens per chunk
CHUNK_OVERLAP = 100    # overlap tokens
APPROX_CHARS_PER_TOKEN = 4  # rough estimate


class TextChunker:
    """
    Splits text into overlapping chunks by token estimate.
    Uses word-level splitting for clean boundaries.
    """

    def __init__(self, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP):
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(self, text: str) -> list[str]:
        """Split text into overlapping chunks."""
        if not text or not text.strip():
            return []

        # Split into words (approximate tokenization)
        words = text.split()
        if len(words) == 0:
            return []

        chunks = []
        start = 0

        while start < len(words):
            end = min(start + self.chunk_size, len(words))
            chunk_words = words[start:end]
            chunk_text = " ".join(chunk_words)

            if len(chunk_text.strip()) > 20:  # Skip trivial chunks
                chunks.append(chunk_text)

            if end >= len(words):
                break
            start = end - self.overlap  # Overlap

        return chunks


class CCREmbedder:
    """
    Loads sentence-transformer model and embeds CCR text chunks.
    """

    def __init__(self, model_name: str = MODEL_NAME):
        logger.info(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.chunker = TextChunker()
        self.embedding_dim = self.model.get_sentence_embedding_dimension()
        logger.info(f"Model loaded | Embedding dim: {self.embedding_dim}")

    def embed_texts(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        """Embed a list of text strings. Returns numpy array."""
        return self.model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=False,
            normalize_embeddings=True,
        )

    def process_section(self, section: dict) -> list[dict]:
        """
        Chunk and embed a single CCR section.
        Returns list of chunk dicts ready for Qdrant upsert.
        """
        content = section.get("content_markdown", "")
        if not content.strip():
            return []

        chunks = self.chunker.chunk(content)
        if not chunks:
            return []

        try:
            embeddings = self.embed_texts(chunks)
        except Exception as e:
            logger.error(f"Embedding error for section {section.get('citation', '?')}: {e}")
            return []

        results = []
        for i, (chunk_text, embedding) in enumerate(zip(chunks, embeddings)):
            results.append({
                "chunk_id": f"{section.get('citation', section.get('source_url', 'unknown'))}__chunk_{i}",
                "chunk_index": i,
                "total_chunks": len(chunks),
                "text": chunk_text,
                "embedding": embedding.tolist(),
                "metadata": {
                    "title_number": section.get("title_number", ""),
                    "title_name": section.get("title_name", ""),
                    "chapter": section.get("chapter", ""),
                    "section_number": section.get("section_number", ""),
                    "section_heading": section.get("section_heading", ""),
                    "citation": section.get("citation", ""),
                    "breadcrumb_path": section.get("breadcrumb_path", ""),
                    "source_url": section.get("source_url", ""),
                    "extraction_status": section.get("extraction_status", ""),
                    "word_count": section.get("word_count", 0),
                },
            })
        return results

    def stream_sections(self, jsonl_path: Path = SECTIONS_FILE) -> Generator:
        """Stream sections from JSONL file to avoid loading all into memory."""
        if not jsonl_path.exists():
            raise FileNotFoundError(f"Sections file not found: {jsonl_path}")

        with open(jsonl_path, encoding="utf-8") as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    yield json.loads(line)
                except json.JSONDecodeError as e:
                    logger.warning(f"JSON parse error on line {line_num}: {e}")
                    continue

    def get_section_count(self, jsonl_path: Path = SECTIONS_FILE) -> int:
        """Count total sections in JSONL for progress bar."""
        if not jsonl_path.exists():
            return 0
        count = 0
        with open(jsonl_path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    count += 1
        return count
