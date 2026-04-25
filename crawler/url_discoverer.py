import asyncio
import json
import logging
import os
import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse
from collections import deque
from datetime import datetime

import aiohttp
from bs4 import BeautifulSoup
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn

# --- Configuration (CORNELL LII PIVOT) ---
BASE_URL = "https://www.law.cornell.edu/regulations/california"
ALLOWED_DOMAIN = "www.law.cornell.edu"
DATA_DIR = Path("data")
LOGS_DIR = Path("logs")
DISCOVERED_URLS_FILE = DATA_DIR / "discovered_urls.jsonl"
CHECKPOINT_FILE = DATA_DIR / "discovery_checkpoint.json"

for d in [DATA_DIR, LOGS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler(LOGS_DIR / "discovery.log", encoding="utf-8"), logging.StreamHandler()]
)
logger = logging.getLogger(__name__)
console = Console()

class URLDiscoverer:
    def __init__(self, max_pages=10000): # Increased for 6000+ sections
        self.max_pages = max_pages
        self.visited = set()
        
        # Seed the queue with all Titles to speed up discovery
        titles = [f"https://www.law.cornell.edu/regulations/california/title-{i}" for i in range(1, 29)]
        # Skip Title 6 and 26 if they don't exist (CCR has some gaps)
        self.queue = deque([BASE_URL] + titles)
        
        self.discovered_sections = set()
        self.pages_crawled = 0
        self.load_checkpoint()

    def load_checkpoint(self):
        if CHECKPOINT_FILE.exists():
            try:
                with open(CHECKPOINT_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.visited = set(data.get("visited", []))
                    self.queue = deque(data.get("queue", [BASE_URL]))
                    self.discovered_sections = set(data.get("discovered_sections", []))
                    self.pages_crawled = data.get("pages_crawled", 0)
                logger.info(f"Loaded checkpoint: {len(self.visited)} visited, {len(self.queue)} in queue")
            except Exception as e:
                logger.error(f"Failed to load checkpoint: {e}")

    def save_checkpoint(self):
        data = {
            "visited": list(self.visited),
            "queue": list(self.queue),
            "discovered_sections": list(self.discovered_sections),
            "pages_crawled": self.pages_crawled
        }
        with open(CHECKPOINT_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)

    def is_valid_url(self, url):
        parsed = urlparse(url)
        if parsed.netloc and ALLOWED_DOMAIN not in parsed.netloc:
            return False
        
        # Focus strictly on CCR paths
        if "/regulations/california" not in url:
            return False
            
        # Avoid common noise
        skip = ["/lii/", "/donate", "/search", "/about", "/states", "/uniform", "/federal", "/world", "#"]
        if any(s in url.lower() for s in skip):
            return False
            
        return True

    def classify_url(self, url):
        # Cornell Section pattern: .../N-CCR-M
        if "-CCR-" in url:
            return "section"
        # Cornell Browse pattern
        browse_patterns = ["/title-", "/division-", "/chapter-", "/subchapter-", "/article-", "/group-", "/subgroup-"]
        if any(p in url for p in browse_patterns):
            return "browse"
        return "other"

    async def fetch_page(self, session, url):
        try:
            # Better headers to avoid bot detection
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
            }
            async with session.get(url, headers=headers, timeout=30) as response:
                if response.status == 200:
                    return await response.text()
                elif response.status == 403:
                    logger.warning(f"Blocked (403) at {url}")
        except Exception as e:
            logger.error(f"Fetch error {url}: {e}")
        return None

    async def run(self):
        console.print(f"[bold cyan]Starting URL Discovery (Cornell Mirror) from {BASE_URL}[/bold cyan]")
        
        async with aiohttp.ClientSession() as session:
            with Progress(SpinnerColumn(), TextColumn("[blue]{task.description}"), BarColumn(), TimeElapsedColumn(), console=console) as progress:
                task = progress.add_task("Discovering URLs...", total=None)

                while self.queue and self.pages_crawled < self.max_pages:
                    url = self.queue.popleft()
                    if url in self.visited:
                        continue
                    
                    self.visited.add(url)
                    html = await self.fetch_page(session, url)
                    if not html:
                        continue

                    self.pages_crawled += 1
                    
                    soup = BeautifulSoup(html, "lxml")
                    for a in soup.find_all("a", href=True):
                        href = a["href"]
                        full_url = urljoin(url, href).split("#")[0]
                        
                        if self.is_valid_url(full_url):
                            url_type = self.classify_url(full_url)
                            if url_type == "section":
                                if full_url not in self.discovered_sections:
                                    self.discovered_sections.add(full_url)
                                    with open(DISCOVERED_URLS_FILE, "a", encoding="utf-8") as f:
                                        f.write(json.dumps({"url": full_url}) + "\n")
                            elif url_type == "browse":
                                if full_url not in self.visited and full_url not in self.queue:
                                    self.queue.append(full_url)

                    progress.update(task, description=f"Discovering... (Found {len(self.discovered_sections)} sections, {len(self.queue)} in queue)")

                    if self.pages_crawled % 50 == 0:
                        self.save_checkpoint()
                    
                    await asyncio.sleep(0.2) # Throttling

        self.save_checkpoint()
        console.print(f"[bold green]Discovery Complete![/bold green]")
        console.print(f"Total pages crawled: {self.pages_crawled}")
        console.print(f"Total sections discovered: {len(self.discovered_sections)}")

if __name__ == "__main__":
    asyncio.run(URLDiscoverer().run())
