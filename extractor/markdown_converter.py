"""
markdown_converter.py — HTML to Clean Markdown Converter

Strips ads, scripts, nav elements and converts content to clean Markdown.
"""

import re
from bs4 import BeautifulSoup


# Tags to completely remove (with their content)
REMOVE_TAGS = [
    "script", "style", "noscript", "iframe", "svg",
    "header", "footer", "nav", "aside",
    "advertisement", "ads",
]

# CSS class/ID patterns indicating non-content elements
NOISE_PATTERNS = [
    "ad", "advertisement", "sidebar", "menu", "nav",
    "cookie", "banner", "popup", "modal", "social",
    "share", "comment", "footer", "header",
]


def remove_noise_elements(soup: BeautifulSoup) -> BeautifulSoup:
    """Remove non-content elements from parsed HTML."""
    # Remove by tag name
    for tag_name in REMOVE_TAGS:
        for tag in soup.find_all(tag_name):
            tag.decompose()

    # Remove by class/id patterns
    for element in soup.find_all(True):
        classes = element.get("class", [])
        elem_id = element.get("id", "")
        class_str = " ".join(classes).lower()
        id_str = elem_id.lower()

        for pattern in NOISE_PATTERNS:
            if pattern in class_str or pattern in id_str:
                element.decompose()
                break

    return soup


def html_to_markdown(html: str, pre_cleaned_markdown: str = None) -> str:
    """
    Convert HTML content to clean Markdown.

    If Crawl4AI already provided markdown, use that (it's usually better).
    Otherwise, parse HTML and convert manually.
    """
    # Prefer Crawl4AI's markdown if available and substantial
    if pre_cleaned_markdown and len(pre_cleaned_markdown.strip()) > 200:
        return clean_markdown(pre_cleaned_markdown)

    if not html:
        return ""

    try:
        from markdownify import markdownify as md

        soup = BeautifulSoup(html, "lxml")
        soup = remove_noise_elements(soup)

        # Try to isolate the main content area
        main_content = (
            soup.find("main")
            or soup.find("article")
            or soup.find("div", {"class": re.compile(r"content|main|body", re.I)})
            or soup.find("body")
            or soup
        )

        cleaned_html = str(main_content)
        result = md(
            cleaned_html,
            heading_style="ATX",
            bullets="-",
            convert=["a", "b", "strong", "em", "i", "h1", "h2", "h3", "h4", "h5", "p",
                     "ul", "ol", "li", "table", "thead", "tbody", "tr", "th", "td", "br"],
        )
        return clean_markdown(result)

    except ImportError:
        # Fallback: simple text extraction
        soup = BeautifulSoup(html, "lxml")
        return clean_markdown(soup.get_text(separator="\n", strip=True))


def clean_markdown(text: str) -> str:
    """Post-process Markdown: remove excessive blank lines, whitespace, etc."""
    if not text:
        return ""

    # Remove excessive blank lines (more than 2)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Remove lines that are just whitespace
    lines = [line.rstrip() for line in text.split("\n")]
    text = "\n".join(lines)

    # Remove common boilerplate phrases
    boilerplate = [
        r"(?i)skip to main content",
        r"(?i)cookie policy",
        r"(?i)accept cookies",
        r"(?i)privacy policy",
        r"(?i)terms of service",
        r"(?i)all rights reserved",
        r"(?i)westlaw.*?login",
    ]
    for pattern in boilerplate:
        text = re.sub(pattern, "", text)

    return text.strip()


def extract_text_content(html: str) -> str:
    """Simple plain text extraction (fallback)."""
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(REMOVE_TAGS):
        tag.decompose()
    return soup.get_text(separator=" ", strip=True)
