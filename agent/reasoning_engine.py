"""
reasoning_engine.py — Post-Processing and Hallucination Detection

Validates LLM output against retrieved context to detect citations
that were not actually in the retrieved documents.
"""

import re
import logging
from typing import Optional

logger = logging.getLogger("ccr.reasoning")

CITATION_PATTERN = re.compile(
    r"(\d+)\s+CCR\s+§\s*(\d+(?:\.\d+)*)",
    re.IGNORECASE,
)


def extract_citations_from_text(text: str) -> list[str]:
    """Extract all CCR citations mentioned in a text."""
    matches = CITATION_PATTERN.findall(text)
    return [f"{title} CCR § {section}" for title, section in matches]


def extract_citations_from_context(retrieved_docs: list[dict]) -> set[str]:
    """Get all citations available in retrieved context."""
    citations = set()
    for doc in retrieved_docs:
        citation = doc.get("citation", "")
        if citation:
            citations.add(citation)
        # Also check text body for inline citations
        text_citations = extract_citations_from_text(doc.get("text", ""))
        citations.update(text_citations)
    return citations


def detect_hallucinations(
    llm_response: str,
    retrieved_docs: list[dict],
) -> dict:
    """
    Check if LLM cited sections that don't appear in retrieved context.

    Returns:
        {
            "hallucinated_citations": [...],  # citations in response but NOT in context
            "valid_citations": [...],         # citations confirmed in context
            "hallucination_detected": bool,
        }
    """
    response_citations = set(extract_citations_from_text(llm_response))
    context_citations = extract_citations_from_context(retrieved_docs)

    hallucinated = response_citations - context_citations
    valid = response_citations & context_citations

    if hallucinated:
        logger.warning(
            f"[WARNING] Potential hallucination: {hallucinated} not found in retrieved context"
        )

    return {
        "hallucinated_citations": list(hallucinated),
        "valid_citations": list(valid),
        "hallucination_detected": len(hallucinated) > 0,
    }


def format_context_for_prompt(retrieved_docs: list[dict], max_chars: int = 4000) -> str:
    """
    Format retrieved chunks as structured context for the LLM prompt.
    Respects token budget by truncating if needed.
    """
    parts = []
    total_chars = 0

    for i, doc in enumerate(retrieved_docs, 1):
        citation = doc.get("citation", "Unknown")
        heading = doc.get("section_heading", "")
        text = doc.get("text", "")
        url = doc.get("source_url", "")
        score = doc.get("score", 0)

        entry = (
            f"[Context {i}] {citation}"
            + (f" — {heading}" if heading else "")
            + f" (relevance: {score:.2f})\n"
            + text
            + (f"\nSource: {url}" if url else "")
        )

        if total_chars + len(entry) > max_chars:
            # Truncate this entry to fit
            remaining = max_chars - total_chars
            if remaining > 100:
                entry = entry[:remaining] + "... [truncated]"
                parts.append(entry)
            break

        parts.append(entry)
        total_chars += len(entry)

    return "\n\n---\n\n".join(parts)


def score_response_quality(llm_response: str, hallucination_check: dict) -> dict:
    """
    Score the quality of an LLM response.

    Returns dict with quality metrics.
    """
    has_disclaimer = "disclaimer" in llm_response.lower() or "not legal advice" in llm_response.lower()
    has_citation = len(hallucination_check["valid_citations"]) > 0
    has_explanation = len(llm_response) > 200
    is_hallucination_free = not hallucination_check["hallucination_detected"]

    score = sum([has_disclaimer, has_citation, has_explanation, is_hallucination_free])
    quality = ["poor", "fair", "good", "very good", "excellent"][score]

    return {
        "quality": quality,
        "score": score,
        "max_score": 4,
        "has_citation": has_citation,
        "has_disclaimer": has_disclaimer,
        "has_explanation": has_explanation,
        "hallucination_free": is_hallucination_free,
    }
