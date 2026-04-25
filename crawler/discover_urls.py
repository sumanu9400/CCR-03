"""
discover_urls.py — BFS URL Discovery for California Code of Regulations

Usage:
    python crawler/discover_urls.py
    python crawler/discover_urls.py --max-pages 100
    python crawler/discover_urls.py --titles 17 22 --max-pages 200
"""

import asyncio
import argparse
import json
import logging
import os
import sys
import time
from collections import deque
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
from rich.logging import RichHandler

# ── Setup paths ────────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR = ROOT / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)
CRAWLER_DIR = ROOT / "crawler"

CHECKPOINT_FILE = CRAWLER_DIR / "checkpoint.json"
URL_QUEUE_FILE = CRAWLER_DIR / "url_queue.json"
RAW_URLS_FILE = DATA_DIR / "raw_urls.json"

# ── Logging ────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[
        RichHandler(rich_tracebacks=True),
        logging.FileHandler(LOGS_DIR / "crawl.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("ccr.discover")
console = Console()

# ── Constants ──────────────────────────────────────────────────────────────────
BASE_URL = "https://govt.westlaw.com/calregs"
ALLOWED_DOMAIN = "govt.westlaw.com"

# URL patterns that indicate CCR content (not login/ads/etc.)
SECTION_PATTERNS = [
    "/calregs/Document/",
    "/calregs/Browse/Home/",
]

SKIP_PATTERNS = [
    "javascript:",
    "mailto:",
    "#",
    "/signin",
    "/logout",
    "/cart",
    "/account",
    "westlaw.com/search",
]


def is_content_url(url: str) -> bool:
    """Check if URL is a CCR content page worth crawling."""
    parsed = urlparse(url)
    if parsed.netloc and ALLOWED_DOMAIN not in parsed.netloc:
        return False
    for skip in SKIP_PATTERNS:
        if skip in url:
            return False
    return True


def classify_url(url: str) -> str:
    """Classify URL type: title | section | index | unknown"""
    if "/Document/" in url:
        return "section"
    if "/Browse/Home/" in url:
        # Check if it's a deep browse (chapter/section) or top-level
        if url.count("/") > 6:
            return "chapter"
        return "title"
    return "index"


def extract_links(html: str, base_url: str) -> list[str]:
    """Extract all valid internal links from HTML."""
    soup = BeautifulSoup(html, "lxml")
    links = []
    for a_tag in soup.find_all("a", href=True):
        href = a_tag["href"].strip()
        if not href:
            continue
        # Resolve relative URLs
        full_url = urljoin(base_url, href)
        # Strip fragments
        full_url = full_url.split("#")[0]
        if is_content_url(full_url) and full_url.startswith("http"):
            links.append(full_url)
    return list(set(links))


def load_checkpoint() -> dict:
    """Load existing checkpoint if available."""
    if CHECKPOINT_FILE.exists():
        with open(CHECKPOINT_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"visited": [], "queue": [BASE_URL], "failed": [], "last_saved": None}


def save_checkpoint(visited: set, queue: deque, failed: list, discovered: list):
    """Save current state to checkpoint file."""
    checkpoint = {
        "visited": list(visited),
        "queue": list(queue),
        "failed": failed,
        "discovered": discovered,
        "last_saved": datetime.utcnow().isoformat(),
        "stats": {
            "visited_count": len(visited),
            "queue_count": len(queue),
            "discovered_count": len(discovered),
            "failed_count": len(failed),
        },
    }
    with open(CHECKPOINT_FILE, "w", encoding="utf-8") as f:
        json.dump(checkpoint, f, indent=2)
    logger.info(f"✅ Checkpoint saved | visited={len(visited)} queue={len(queue)} discovered={len(discovered)}")


async def fetch_page(url: str, session, timeout: int = 30) -> str | None:
    """Fetch a single page and return HTML content."""
    try:
        import aiohttp
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=timeout)) as resp:
            if resp.status == 200:
                return await resp.text()
            else:
                logger.warning(f"HTTP {resp.status} for {url}")
                return None
    except Exception as e:
        logger.error(f"Fetch error for {url}: {e}")
        return None


async def crawl4ai_fetch(url: str) -> str | None:
    """Use Crawl4AI for JavaScript-rendered pages."""
    try:
        from crawl4ai import AsyncWebCrawler
        async with AsyncWebCrawler(verbose=False) as crawler:
            result = await crawler.arun(url=url)
            if result.success:
                return result.html
            return None
    except Exception as e:
        logger.error(f"Crawl4AI error for {url}: {e}")
        return None


async def discover_urls(
    max_pages: int = 500,
    title_filter: list[str] = None,
    checkpoint_interval: int = 50,
) -> list[dict]:
    """
    BFS URL discovery starting from CCR homepage.
    Returns list of discovered URL metadata dicts.
    """
    import aiohttp

    # Load or initialize state
    checkpoint = load_checkpoint()
    visited: set = set(checkpoint.get("visited", []))
    queue: deque = deque(checkpoint.get("queue", [BASE_URL]))
    failed: list = checkpoint.get("failed", [])
    discovered: list = checkpoint.get("discovered", [])

    discovered_urls = set(d["url"] for d in discovered)

    console.print(f"\n[bold cyan]🕷️  CCR URL Discovery Starting[/bold cyan]")
    console.print(f"   Base URL  : {BASE_URL}")
    console.print(f"   Max Pages : {max_pages}")
    console.print(f"   Titles    : {title_filter or 'ALL'}")
    console.print(f"   Resuming  : {len(visited)} visited, {len(queue)} queued\n")

    pages_crawled = 0

    connector = aiohttp.TCPConnector(limit=3, ssl=False)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    with Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Discovering URLs...", total=max_pages)

        async with aiohttp.ClientSession(connector=connector, headers=headers) as session:
            while queue and pages_crawled < max_pages:
                url = queue.popleft()

                if url in visited:
                    continue
                visited.add(url)

                # Apply title filter if specified
                if title_filter:
                    skip = True
                    for t in title_filter:
                        if f"title-{t}" in url.lower() or f"Title{t}" in url or f"/%22{t}%22" in url:
                            skip = False
                            break
                    # Always allow index/top-level pages
                    if classify_url(url) == "index":
                        skip = False
                    if skip and classify_url(url) != "index":
                        continue

                # Try aiohttp first, fall back to Crawl4AI for dynamic pages
                html = await fetch_page(url, session)
                if not html or len(html) < 500:
                    logger.info(f"Falling back to Crawl4AI for: {url}")
                    html = await crawl4ai_fetch(url)

                if not html:
                    failed.append({"url": url, "reason": "fetch_failed", "timestamp": datetime.utcnow().isoformat()})
                    pages_crawled += 1
                    progress.advance(task)
                    continue

                # Extract and classify this URL
                url_type = classify_url(url)
                if url not in discovered_urls:
                    meta = {
                        "url": url,
                        "type": url_type,
                        "discovered_at": datetime.utcnow().isoformat(),
                    }
                    # Try to get page title
                    soup = BeautifulSoup(html, "lxml")
                    title_tag = soup.find("title")
                    if title_tag:
                        meta["page_title"] = title_tag.get_text(strip=True)
                    discovered.append(meta)
                    discovered_urls.add(url)

                # Extract child links and enqueue
                links = extract_links(html, url)
                new_links = [l for l in links if l not in visited]
                for link in new_links:
                    queue.append(link)

                pages_crawled += 1
                progress.advance(task)
                progress.update(
                    task,
                    description=f"Discovering... [visited={len(visited)} found={len(discovered)} queue={len(queue)}]",
                )

                # Checkpoint every N pages
                if pages_crawled % checkpoint_interval == 0:
                    save_checkpoint(visited, queue, failed, discovered)

                # Polite delay
                await asyncio.sleep(float(os.getenv("REQUEST_DELAY", "1.0")))

    # Final save
    save_checkpoint(visited, queue, failed, discovered)

    # Write final URL list
    with open(RAW_URLS_FILE, "w", encoding="utf-8") as f:
        json.dump(discovered, f, indent=2)

    # Write failed list
    failed_file = DATA_DIR / "failed_urls.json"
    with open(failed_file, "w", encoding="utf-8") as f:
        json.dump(failed, f, indent=2)

    console.print(f"\n[bold green]✅ Discovery Complete![/bold green]")
    console.print(f"   Total Discovered : {len(discovered)}")
    console.print(f"   Total Visited    : {len(visited)}")
    console.print(f"   Failed           : {len(failed)}")
    console.print(f"   Output           : {RAW_URLS_FILE}")

    return discovered


def main():
    parser = argparse.ArgumentParser(description="CCR URL Discoverer")
    parser.add_argument("--max-pages", type=int, default=int(os.getenv("MAX_PAGES", 500)))
    parser.add_argument("--titles", nargs="+", help="Crawl specific titles only (e.g. --titles 17 22)")
    parser.add_argument("--checkpoint-interval", type=int, default=int(os.getenv("CHECKPOINT_INTERVAL", 50)))
    parser.add_argument("--reset", action="store_true", help="Reset checkpoint and start fresh")
    args = parser.parse_args()

    if args.reset and CHECKPOINT_FILE.exists():
        CHECKPOINT_FILE.unlink()
        console.print("[yellow]⚠️  Checkpoint reset.[/yellow]")

    # Load .env
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass

    asyncio.run(
        discover_urls(
            max_pages=args.max_pages,
            title_filter=args.titles,
            checkpoint_interval=args.checkpoint_interval,
        )
    )


if __name__ == "__main__":
    main()
