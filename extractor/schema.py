"""
schema.py — Pydantic Models for CCR Data Structures
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, validator


class CCRSection(BaseModel):
    """
    Canonical data model for a single CCR regulation section.
    Every field has a fallback so partial data is still stored.
    """

    title_number: str = Field(default="", description="CCR Title number (e.g., '17')")
    title_name: str = Field(default="", description="CCR Title name (e.g., 'Public Health')")
    chapter: str = Field(default="", description="Chapter name/number")
    article: str = Field(default="", description="Article name/number (if applicable)")
    section_number: str = Field(default="", description="Section number (e.g., '1234')")
    section_heading: str = Field(default="", description="Section heading/title")
    citation: str = Field(default="", description="Full citation (e.g., '17 CCR § 1234')")
    breadcrumb_path: str = Field(default="", description="Full breadcrumb path")
    source_url: str = Field(description="Source URL")
    content_markdown: str = Field(default="", description="Section content in Markdown")
    word_count: int = Field(default=0, description="Word count of content")
    retrieved_at: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="ISO timestamp of retrieval",
    )
    extraction_status: str = Field(
        default="complete",
        description="Status: complete | partial | failed",
    )
    extraction_notes: str = Field(
        default="", description="Notes on any extraction issues"
    )

    @validator("citation", always=True)
    def build_citation(cls, v, values):
        """Auto-build citation if not set."""
        if v:
            return v
        title = values.get("title_number", "")
        section = values.get("section_number", "")
        if title and section:
            return f"{title} CCR § {section}"
        return v

    @validator("word_count", always=True)
    def count_words(cls, v, values):
        content = values.get("content_markdown", "")
        return len(content.split()) if content else 0

    def to_dict(self) -> dict:
        return self.model_dump()


class CrawlStats(BaseModel):
    """Statistics for crawl coverage reporting."""

    total_urls_discovered: int = 0
    total_sections_extracted: int = 0
    total_failed: int = 0
    retry_successes: int = 0
    final_missing: int = 0
    coverage_percent: float = 0.0
    titles_found: list[str] = Field(default_factory=list)
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
