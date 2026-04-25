"""
crawl_sections.py — Crawl CCR Section Pages and Extract Content

Usage:
    python crawler/crawl_sections.py
    python crawler/crawl_sections.py --max 100
    python crawler/crawl_sections.py --section-urls-only
"""

import asyncio
import argparse
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, MofNCompleteColumn, TimeRemainingColumn
from rich.logging import RichHandler

# ── Setup paths ────────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"
LOGS_DIR = ROOT / "logs"
sys.path.insert(0, str(ROOT))

RAW_URLS_FILE = DATA_DIR / "raw_urls.json"
SECTIONS_FILE = DATA_DIR / "sections.jsonl"
FAILED_FILE = DATA_DIR / "failed_urls.json"

# ── Logging ────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[
        RichHandler(rich_tracebacks=True),
        logging.FileHandler(LOGS_DIR / "crawl.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("ccr.crawl")
console = Console()


async def crawl_with_crawl4ai(url: str) -> dict | None:
    """
    Use Crawl4AI AsyncWebCrawler to fetch a section page.
    Returns dict with html and markdown content.
    """
    try:
        from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode

        browser_conf = BrowserConfig(headless=True, verbose=False)
        run_conf = CrawlerRunConfig(cache_mode=CacheMode.BYPASS)

        async with AsyncWebCrawler(config=browser_conf) as crawler:
            result = await crawler.arun(url=url, config=run_conf)
            if result.success:
                return {
                    "html": result.html or "",
                    "markdown": result.markdown or "",
                    "cleaned_html": result.cleaned_html or "",
                }
            else:
                logger.warning(f"Crawl4AI failed for {url}: {result.error_message}")
                return None
    except Exception as e:
        logger.error(f"Crawl4AI exception for {url}: {e}")
        return None


async def process_url(
    url_meta: dict,
    retry_mgr,
    semaphore: asyncio.Semaphore,
    progress,
    task_id,
) -> dict | None:
    """Process a single URL: crawl → parse → return structured section."""
    from extractor.parser import parse_section_page
    from extractor.markdown_converter import html_to_markdown

    async with semaphore:
        url = url_meta["url"]
        url_type = url_meta.get("type", "unknown")

        # Only process section/chapter pages
        if url_type not in ("section", "chapter", "unknown"):
            progress.advance(task_id)
            return None

        async def do_crawl():
            return await crawl_with_crawl4ai(url)

        result = await retry_mgr.execute_with_retry(url, do_crawl)

        if not result:
            progress.advance(task_id)
            return None

        # Parse and structure the section
        try:
            section = parse_section_page(
                html=result["html"],
                markdown=result.get("markdown", ""),
                source_url=url,
            )
            if section:
                logger.info(f"✅ Extracted: {section.get('citation', url)}")
            progress.advance(task_id)
            return section
        except Exception as e:
            logger.error(f"Parse error for {url}: {e}")
            progress.advance(task_id)
            return None


async def crawl_sections(
    max_urls: int = None,
    section_only: bool = False,
    max_workers: int = 3,
):
    """Main crawling pipeline."""
    from crawler.retry_manager import RetryManager

    # Load discovered URLs
    if not RAW_URLS_FILE.exists():
        console.print("[bold red]❌ raw_urls.json not found. Run discover_urls.py first.[/bold red]")
        return

    with open(RAW_URLS_FILE, encoding="utf-8") as f:
        all_urls = json.load(f)

    # Filter to sections only if requested
    if section_only:
        urls_to_crawl = [u for u in all_urls if u.get("type") == "section"]
    else:
        urls_to_crawl = [u for u in all_urls if u.get("type") in ("section", "chapter", "unknown")]

    if max_urls:
        urls_to_crawl = urls_to_crawl[:max_urls]

    # Load already-processed URLs to support resume
    already_done = set()
    if SECTIONS_FILE.exists():
        with open(SECTIONS_FILE, encoding="utf-8") as f:
            for line in f:
                try:
                    obj = json.loads(line)
                    already_done.add(obj.get("source_url", ""))
                except:
                    pass

    urls_to_crawl = [u for u in urls_to_crawl if u["url"] not in already_done]

    console.print(f"\n[bold cyan]📄 CCR Section Crawler[/bold cyan]")
    console.print(f"   URLs to crawl  : {len(urls_to_crawl)}")
    console.print(f"   Already done   : {len(already_done)}")
    console.print(f"   Max workers    : {max_workers}\n")

    if not urls_to_crawl:
        console.print("[green]✅ All URLs already crawled![/green]")
        return

    retry_mgr = RetryManager(max_retries=3, base_delay=1.0)
    semaphore = asyncio.Semaphore(max_workers)

    sections_written = 0
    failed_urls = []

    # Load existing failed list
    if FAILED_FILE.exists():
        with open(FAILED_FILE, encoding="utf-8") as f:
            failed_urls = json.load(f)

    with Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        TimeRemainingColumn(),
        console=console,
    ) as progress:
        task_id = progress.add_task("Crawling sections...", total=len(urls_to_crawl))

        # Process in batches to control memory
        BATCH_SIZE = 20
        for i in range(0, len(urls_to_crawl), BATCH_SIZE):
            batch = urls_to_crawl[i : i + BATCH_SIZE]

            tasks = [
                process_url(url_meta, retry_mgr, semaphore, progress, task_id)
                for url_meta in batch
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Write results to JSONL
            with open(SECTIONS_FILE, "a", encoding="utf-8") as out_f:
                for url_meta, result in zip(batch, results):
                    if isinstance(result, Exception):
                        logger.error(f"Task exception for {url_meta['url']}: {result}")
                        failed_urls.append({
                            "url": url_meta["url"],
                            "reason": str(result),
                            "timestamp": datetime.utcnow().isoformat(),
                        })
                    elif result:
                        out_f.write(json.dumps(result, ensure_ascii=False) + "\n")
                        sections_written += 1
                    else:
                        failed_urls.append({
                            "url": url_meta["url"],
                            "reason": "no_content_extracted",
                            "timestamp": datetime.utcnow().isoformat(),
                        })

            # Save failed list after each batch
            with open(FAILED_FILE, "w", encoding="utf-8") as f:
                json.dump(failed_urls, f, indent=2)

    # Print retry stats
    stats = retry_mgr.get_stats()
    retried_total = stats.get('total_retried', 0)
    permanent_fail = len(failed_urls)
    
    retry_report = {
        "total_failed": permanent_fail + retried_total,
        "retried_success": retried_total,
        "permanent_failures": permanent_fail
    }
    
    console.print(f"\n[bold green]✅ Crawling Complete![/bold green]")
    console.print("Retry Report:")
    console.print(json.dumps(retry_report, indent=2))
    console.print(f"   Sections written : {sections_written}")
    console.print(f"   Output           : {SECTIONS_FILE}")

def main():
    parser = argparse.ArgumentParser(description="CCR Section Crawler")
    parser.add_argument("--max", type=int, default=None, help="Max URLs to crawl")
    parser.add_argument("--section-urls-only", action="store_true")
    parser.add_argument("--workers", type=int, default=int(os.getenv("MAX_WORKERS", 3)))
    args = parser.parse_args()

    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass

    asyncio.run(
        crawl_sections(
            max_urls=args.max,
            section_only=args.section_urls_only,
            max_workers=args.workers,
        )
    )


if __name__ == "__main__":
    main()
