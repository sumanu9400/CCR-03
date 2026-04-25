# Deep Dive: The CCR Extraction Engine

This document provides a line-by-line logical explanation of the **Extraction Pipeline**. This is perfect for an interview if the interviewer asks: *"How exactly did you handle the messy data from the web?"*

---

## Step 1: URL Discovery & Breadth-First Search
**File:** `url_discoverer.py`
*   **The Problem:** You can't just guess the URLs. The CCR is a deep hierarchy (Title -> Division -> Chapter -> Section).
*   **The Logic:** 
    1.  Start at the "Table of Contents" page.
    2.  Use a **Breadth-First Search (BFS)** algorithm to find all links that match the pattern `/regulations/california/`.
    3.  **Filter Logic:** The script identifies if a link is a "Container" (Title/Chapter) or a "Leaf" (Section).
    4.  **Persistence:** Every found URL is written immediately to `discovered_urls.jsonl`. This acts as a "Checkpointer"—if the internet goes down, you don't lose your 20,000 found links.

---

## Step 2: The Network Layer (Resilience)
**File:** `section_extractor.py`
*   **Concurrency Control:** We use `asyncio.Semaphore(5)`. This ensures we never have more than 5 active requests. This prevents the server from flagging us as a DDoS attack.
*   **Anti-Scraping Headers:** We pass a custom `User-Agent` (Mozilla/5.0...) to look like a Chrome browser. Without this, Cornell/Westlaw returns an immediate `403 Forbidden`.
*   **Exponential Backoff:** If we get a `503 Service Unavailable`, the script doesn't just crash. It waits 1 second, then 2 seconds, then 4 seconds. This "Mathematical Backoff" allows the server to breathe before we try again.

---

## Step 3: Structural Parsing (The "Surgical" Step)
**File:** `extractor/cornell_parser.py`
This is where we turn a messy webpage into clean data.

### 3.1. Isolating the "Signal" from "Noise"
*   We use `soup.find("main")` or `soup.find("div", id="content")`.
*   **Noise Deletion:** We run a loop to `decompose()` (delete) any `nav`, `footer`, `script`, or `style` tags found *inside* the content area.

### 3.2. Normalizing the Citation (Regex)
*   We use a Regular Expression: `r'/(\d+)-CCR-([\w\.]+)'`.
*   This extracts the **Title Number** and **Section Number** directly from the URL. 
*   **Example:** `10-CCR-2699.631` → Title: `10`, Section: `2699.631`. 
*   This ensures that even if the page text is slightly different, the **Citation Key** is always standard.

### 3.3. Breadcrumb Reconstruction
*   We look for the `<ul class="breadcrumb">`.
*   We iterate through each `<li>` and join them with ` > `.
*   **Result:** `California Code of Regulations > Title 10 > Chapter 5 > Section 2699.631`. This gives the LLM context about the law's hierarchy.

---

## Step 4: Markdown Conversion (LLM Optimization)
**File:** `extractor/markdown_converter.py`
*   **Why Markdown?** LLMs understand Markdown better than raw HTML or plain text because it preserves the **Semantic Structure** (headings, lists, tables).
*   **Tag Mapping:** We use `markdownify` to specifically map:
    *   `<b>` and `<strong>` to `**`
    *   `<h1>` to `#`
    *   `<li>` to `-`
*   **Post-Processing:** We use `re.sub(r"\n{3,}", "\n\n", text)` to remove excessive white space, which saves on **Token Costs** when sending data to the LLM.

---

## Step 5: Data Integrity & Deduplication
*   **The Check:** Before saving, we check if the `len(content_markdown) > 200`. If it's shorter, it's likely a "Broken Page" or "Access Denied" page, and we log it as a failure instead of indexing it.
*   **Deduplication:** We maintain a Python `set()` of all processed Citations. If we encounter a section we've already scraped, we skip it instantly. This prevents the Vector Database from having duplicate "noisy" results.

---

## Step 6: The "Golden Record" Schema
Every extracted section is saved as a single line in a JSONL file with this exact structure:
```json
{
  "section_number": "2699.631",
  "title": "Conflict of Interest Code",
  "citation": "10 CCR § 2699.631",
  "breadcrumb": ["Title 10", "Chapter 5", "Section 2699.631"],
  "content_markdown": "# Section 2699.631...\n\n(Clean legal text here)"
}
```
**Why JSONL?** It allows for "Stream Loading." You can read a 1GB file line-by-line without loading the whole thing into RAM.
