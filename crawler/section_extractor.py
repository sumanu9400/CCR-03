import asyncio
import json
import logging
import os
import sys
from pathlib import Path
from datetime import datetime
import aiohttp
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, MofNCompleteColumn, TimeRemainingColumn

# Ensure extraction logic is importable
ROOT = Path(__file__).parent.parent
sys.path.append(str(ROOT))
from extractor.cornell_parser import parse_cornell_section

# --- Configuration & Paths ---
DATA_DIR = ROOT / "data"
LOGS_DIR = ROOT / "logs"
DISCOVERED_URLS_FILE = DATA_DIR / "discovered_urls.jsonl"
EXTRACTED_FILE = DATA_DIR / "extracted_sections.jsonl"
PROCESSED_LOG = LOGS_DIR / "processed.txt"

# Classified Logs
FAILED_NETWORK = LOGS_DIR / "failed_network.txt"
FAILED_PARSE = LOGS_DIR / "failed_parse.txt"
FAILED_BLOCKED = LOGS_DIR / "blocked.txt"

for d in [DATA_DIR, LOGS_DIR]: d.mkdir(parents=True, exist_ok=True)

console = Console()

class MathematicallyGuaranteedExtractor:
    def __init__(self, max_concurrent=5, retries=3):
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.retries = retries
        self.processed_urls = self._load_processed_urls()
        self.written_sections = set() # For Deduplication
        self.file_lock = asyncio.Lock()
        self._load_existing_sections()

    def _load_processed_urls(self):
        if PROCESSED_LOG.exists():
            return set(PROCESSED_LOG.read_text().splitlines())
        return set()

    def _load_existing_sections(self):
        if EXTRACTED_FILE.exists():
            with open(EXTRACTED_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        data = json.loads(line)
                        key = data.get("citation") or data.get("section_number")
                        if key: self.written_sections.add(key)
                    except: continue

    def is_valid_section_page(self, html):
        if not html: return False
        if "Access Denied" in html or "Cloudflare" in html: return False
        if len(html) < 2000: return False # Cornell pages are usually > 2000 bytes
        return True

    def is_valid_output(self, data):
        return (
            data.get("section_number") and
            data.get("content_markdown") and
            len(data.get("content_markdown", "")) > 200
        )

    def log_failure(self, url, category, reason):
        log_map = {
            "network": FAILED_NETWORK,
            "parse": FAILED_PARSE,
            "blocked": FAILED_BLOCKED
        }
        log_file = log_map.get(category, LOGS_DIR / "failed_other.txt")
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat()} | {reason} | {url}\n")

    async def fetch_with_retry(self, session, url):
        for attempt in range(self.retries):
            try:
                headers = {"User-Agent": "Mozilla/5.0"}
                async with session.get(url, headers=headers, timeout=30) as resp:
                    if resp.status == 200:
                        html = await resp.text()
                        if self.is_valid_section_page(html):
                            return html
                        else:
                            self.log_failure(url, "blocked", f"Invalid HTML (status={resp.status}, len={len(html)})")
                    elif resp.status == 403:
                        self.log_failure(url, "blocked", "HTTP 403")
            except Exception as e:
                if attempt == self.retries - 1:
                    self.log_failure(url, "network", str(e))
                await asyncio.sleep(1 * (attempt + 1))
        return None

    async def process_url(self, session, url, progress, task_id):
        async with self.semaphore:
            if url in self.processed_urls:
                progress.advance(task_id)
                return

            html = await self.fetch_with_retry(session, url)
            if not html:
                progress.advance(task_id)
                return

            try:
                data = parse_cornell_section(html, url)
                if data:
                    # Map to requested schema
                    output = {
                        "section_number": data.get("section_number"),
                        "title": data.get("section_heading") or data.get("title_name"),
                        "citation": data.get("citation"),
                        "breadcrumb": [p.strip() for p in data.get("breadcrumb_path", "").split(">") if p.strip()],
                        "content_markdown": data.get("content_markdown")
                    }
                    
                    if not self.is_valid_output(output):
                        self.log_failure(url, "parse", "Incomplete data or short content")
                        progress.advance(task_id)
                        return

                    # Hard Deduplication
                    key = output["citation"] or output["section_number"]
                    if key in self.written_sections:
                        progress.advance(task_id)
                        return

                    # Concurrency Safety Fix
                    async with self.file_lock:
                        with open(EXTRACTED_FILE, "a", encoding="utf-8") as f:
                            f.write(json.dumps(output, ensure_ascii=False) + "\n")
                        with open(PROCESSED_LOG, "a") as f:
                            f.write(url + "\n")
                    
                    self.written_sections.add(key)
                    self.processed_urls.add(url)
                else:
                    self.log_failure(url, "parse", "Parser returned None")
            except Exception as e:
                self.log_failure(url, "parse", str(e))

            progress.advance(task_id)
            await asyncio.sleep(0.5)

    async def run(self):
        if not DISCOVERED_URLS_FILE.exists():
            console.print("[bold red]No discovered_urls.jsonl found.[/bold red]")
            return

        with open(DISCOVERED_URLS_FILE, "r", encoding="utf-8") as f:
            all_urls = []
            for line in f:
                line = line.strip()
                if not line: continue
                try:
                    all_urls.append(json.loads(line)["url"])
                except Exception:
                    continue

        console.print(f"[bold cyan]Total Discovered URLs: {len(all_urls)}[/bold cyan]")
        console.print(f"[bold cyan]Already processed: {len(self.processed_urls)}[/bold cyan]")
        
        async with aiohttp.ClientSession() as session:
            with Progress(SpinnerColumn(), TextColumn("[blue]{task.description}"), BarColumn(), MofNCompleteColumn(), TimeRemainingColumn(), console=console) as progress:
                task = progress.add_task("Extracting...", total=len(all_urls))
                progress.advance(task, len(self.processed_urls))
                
                # Phase 1: Main Loop
                tasks = [self.process_url(session, url, progress, task) for url in all_urls if url not in self.processed_urls]
                if tasks:
                    await asyncio.gather(*tasks)

                # 1️⃣ Two-Phase Completion Verification (CRITICAL)
                processed_now = self._load_processed_urls()
                missing = set(all_urls) - processed_now
                
                # 2️⃣ Auto-Retry Missing Batch
                if missing:
                    console.print(f"[yellow]Retrying {len(missing)} missing URLs...[/yellow]")
                    retry_tasks = [self.process_url(session, url, progress, task) for url in missing]
                    await asyncio.gather(*retry_tasks)

        # 7️⃣ Final Truth Metric
        extracted_count = sum(1 for _ in open(EXTRACTED_FILE, encoding="utf-8")) if EXTRACTED_FILE.exists() else 0
        failed_count = sum(1 for _ in open(FAILED_NETWORK, encoding="utf-8")) if FAILED_NETWORK.exists() else 0
        failed_count += sum(1 for _ in open(FAILED_PARSE, encoding="utf-8")) if FAILED_PARSE.exists() else 0
        failed_count += sum(1 for _ in open(FAILED_BLOCKED, encoding="utf-8")) if FAILED_BLOCKED.exists() else 0

        console.print(f"""
[bold green]FINAL REPORT:[/bold green]
Discovered URLs: {len(all_urls)}
Processed URLs: {len(self._load_processed_urls())}
Extracted Sections: {extracted_count}
Failures: {failed_count}
Missing URLs: {len(set(all_urls) - self._load_processed_urls())}
""")

if __name__ == "__main__":
    asyncio.run(MathematicallyGuaranteedExtractor().run())
