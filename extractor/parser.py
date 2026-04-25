"""
parser.py — CCR Section Page Parser

Extracts structured data from crawled CCR regulation pages.
Handles:
  - Westlaw CCR page structure
  - Partial extraction with graceful fallbacks
  - Breadcrumb parsing
  - Citation normalization
"""

import re
import logging
from datetime import datetime
from bs4 import BeautifulSoup
from extractor.markdown_converter import html_to_markdown

logger = logging.getLogger("ccr.parser")

# ── Regex patterns for CCR data extraction ─────────────────────────────────────

# Section number: e.g., "§ 1234", "§1234.1", "Section 1234"
SECTION_RE = re.compile(
    r"(?:§\s*|[Ss]ection\s+)(\d+(?:\.\d+)*(?:\s*[-–]\s*\d+(?:\.\d+)*)?)",
    re.IGNORECASE,
)

# Title number: "Title 17", "17 CCR"
TITLE_NUM_RE = re.compile(r"Title\s+(\d+)", re.IGNORECASE)
TITLE_CCR_RE = re.compile(r"(\d+)\s+CCR", re.IGNORECASE)

# Citation: "17 CCR § 1234"
CITATION_RE = re.compile(
    r"(\d+)\s+(?:CCR|Cal\.?\s*Code\s*Regs\.?)\s*§\s*(\d+(?:\.\d+)*)",
    re.IGNORECASE,
)


def extract_title_info(soup: BeautifulSoup, url: str) -> tuple[str, str]:
    """Extract title number and name from page."""
    title_number = ""
    title_name = ""

    # Try breadcrumb first
    breadcrumb = soup.find(
        "nav", attrs={"aria-label": re.compile(r"breadcrumb", re.I)}
    ) or soup.find("ol", class_=re.compile(r"breadcrumb", re.I))

    if breadcrumb:
        items = breadcrumb.find_all("li")
        for item in items:
            text = item.get_text(strip=True)
            m = TITLE_NUM_RE.search(text)
            if m:
                title_number = m.group(1)
                # Next word(s) after "Title N" is the name
                after = text[m.end():].strip(" -–:")
                if after:
                    title_name = after[:100]
                break

    # Try page heading
    if not title_number:
        for tag in soup.find_all(["h1", "h2", "h3"]):
            text = tag.get_text(strip=True)
            m = TITLE_NUM_RE.search(text)
            if m:
                title_number = m.group(1)
                break

    # Try from URL
    if not title_number:
        url_match = re.search(r"title[_-]?(\d+)", url, re.I)
        if url_match:
            title_number = url_match.group(1)

    # Try meta tags
    if not title_number:
        for meta in soup.find_all("meta", attrs={"name": True, "content": True}):
            content = meta.get("content", "")
            m = TITLE_NUM_RE.search(content)
            if m:
                title_number = m.group(1)
                break

    return title_number, title_name


def extract_section_info(soup: BeautifulSoup, url: str) -> tuple[str, str]:
    """Extract section number and heading."""
    section_number = ""
    section_heading = ""

    # Primary: look in H1 or document title
    h1 = soup.find("h1")
    if h1:
        text = h1.get_text(strip=True)
        m = SECTION_RE.search(text)
        if m:
            section_number = m.group(1).strip()
            # Heading is text after the section number
            after = text[m.end():].strip(" .-:")
            if after:
                section_heading = after[:200]

    # Try H2/H3 if H1 has no section
    if not section_number:
        for tag in soup.find_all(["h2", "h3"]):
            text = tag.get_text(strip=True)
            m = SECTION_RE.search(text)
            if m:
                section_number = m.group(1).strip()
                after = text[m.end():].strip(" .-:")
                if after:
                    section_heading = after[:200]
                break

    # Try page title element
    if not section_number:
        page_title = soup.find("title")
        if page_title:
            text = page_title.get_text(strip=True)
            m = SECTION_RE.search(text)
            if m:
                section_number = m.group(1).strip()

    # Try from URL
    if not section_number:
        url_match = re.search(r"[/&?](\d{3,5})(?:[._-]|$)", url)
        if url_match:
            section_number = url_match.group(1)

    return section_number, section_heading


def extract_chapter(soup: BeautifulSoup) -> str:
    """Extract chapter name from breadcrumb or page structure."""
    # Try breadcrumb
    breadcrumb = soup.find(
        "nav", attrs={"aria-label": re.compile(r"breadcrumb", re.I)}
    ) or soup.find("ol", class_=re.compile(r"breadcrumb", re.I))

    if breadcrumb:
        items = breadcrumb.find_all("li")
        for item in items:
            text = item.get_text(strip=True)
            if re.search(r"chapter", text, re.I):
                return text[:100]

    # Try headings
    for tag in soup.find_all(["h2", "h3", "h4"]):
        text = tag.get_text(strip=True)
        if re.search(r"chapter", text, re.I):
            return text[:100]

    return ""


def extract_breadcrumb(soup: BeautifulSoup) -> str:
    """Build full breadcrumb path string."""
    parts = []

    breadcrumb = (
        soup.find("nav", attrs={"aria-label": re.compile(r"breadcrumb", re.I)})
        or soup.find("ol", class_=re.compile(r"breadcrumb", re.I))
        or soup.find("div", class_=re.compile(r"breadcrumb", re.I))
    )

    if breadcrumb:
        items = breadcrumb.find_all("li")
        for item in items:
            text = item.get_text(strip=True)
            if text and text not in ("Home", ""):
                parts.append(text)
        if parts:
            return " > ".join(parts)

    # Fallback: look for any crumb structure
    crumb_div = soup.find("div", id=re.compile(r"breadcrumb|crumb", re.I))
    if crumb_div:
        return crumb_div.get_text(separator=" > ", strip=True)

    return ""


def extract_main_content(soup: BeautifulSoup) -> str:
    """Extract the main regulation text from the page."""
    # Priority: explicit content containers
    selectors = [
        ("div", {"class": re.compile(r"co_content|document-content|section-content|regulation", re.I)}),
        ("div", {"id": re.compile(r"content|main|body|document", re.I)}),
        ("main", {}),
        ("article", {}),
    ]

    for tag, attrs in selectors:
        el = soup.find(tag, attrs)
        if el and len(el.get_text(strip=True)) > 100:
            return str(el)

    # Last resort: body
    body = soup.find("body")
    return str(body) if body else ""


def parse_section_page(html: str, markdown: str, source_url: str) -> dict | None:
    """
    Main parser: extract all structured fields from a CCR section page.

    Returns a dict matching CCRSection schema, or None if page is empty/invalid.
    """
    if not html or len(html.strip()) < 200:
        logger.warning(f"Empty/tiny page for {source_url}")
        return None

    soup = BeautifulSoup(html, "lxml")

    # ── Extract fields ──────────────────────────────────────────────────────────
    title_number, title_name = extract_title_info(soup, source_url)
    section_number, section_heading = extract_section_info(soup, source_url)
    chapter = extract_chapter(soup)
    breadcrumb = extract_breadcrumb(soup)

    # Build citation
    if title_number and section_number:
        citation = f"{title_number} CCR § {section_number}"
    else:
        # Try to find citation directly in text
        text = soup.get_text()
        m = CITATION_RE.search(text)
        if m:
            citation = f"{m.group(1)} CCR § {m.group(2)}"
            if not title_number:
                title_number = m.group(1)
            if not section_number:
                section_number = m.group(2)
        else:
            citation = ""

    # Extract and convert content
    main_html = extract_main_content(soup)
    content_md = html_to_markdown(main_html, pre_cleaned_markdown=markdown)

    # Determine extraction quality
    notes = []
    status = "complete"
    if not title_number:
        notes.append("title_number missing")
        status = "partial"
    if not section_number:
        notes.append("section_number missing")
        status = "partial"
    if len(content_md) < 50:
        notes.append("content too short")
        status = "partial"

    section = {
        "title_number": title_number,
        "title_name": title_name,
        "chapter": chapter,
        "article": "",
        "section_number": section_number,
        "section_heading": section_heading,
        "citation": citation,
        "breadcrumb_path": breadcrumb,
        "source_url": source_url,
        "content_markdown": content_md,
        "word_count": len(content_md.split()),
        "retrieved_at": datetime.utcnow().isoformat(),
        "extraction_status": status,
        "extraction_notes": "; ".join(notes),
    }

    # Must have at least some content
    if not content_md.strip() and status == "partial":
        logger.warning(f"Skipping: no extractable content from {source_url}")
        return None

    return section
