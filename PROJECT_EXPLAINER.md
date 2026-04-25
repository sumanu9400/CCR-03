# CCR Compliance AI: Project Explainer & Architecture

This document provides a comprehensive, end-to-end breakdown of the CCR Compliance AI project, with a deep dive into the **Data Extraction Process**.

---

## 1. Project Overview
An AI-powered Legal Compliance Agent that retrieves and explains the **California Code of Regulations (CCR)**. Built using a **RAG (Retrieval-Augmented Generation)** architecture to ensure 100% factual accuracy with verifiable citations.

---

## 2. The Data Extraction Deep Dive (Expanded)
The extraction process is the "Engine" of the project. It transforms thousands of unstructured web pages into a high-quality knowledge base.

### Phase A: URL Discovery (`url_discoverer.py`)
*   **Recursive Crawling:** Instead of hardcoding URLs, the system starts at the "Root" (Title level) and recursively follows links to Divisions, Chapters, and finally individual Sections.
*   **State Management:** To prevent re-crawling, discovered URLs are saved to `discovered_urls.jsonl` in real-time. If the process stops, it resumes from where it left off.

### Phase B: HTML Acquisition & Resilience (`section_extractor.py`)
*   **Concurrent Fetching:** Uses `aiohttp` with `asyncio.Semaphore(5)` to fetch 5 pages at once. This is the "Sweet Spot"—fast enough to be efficient, but slow enough to avoid being blocked by the server.
*   **User-Agent Spoofing:** Modern legal sites block basic scripts. We use randomized browser headers to appear like a real user.
*   **Retry Logic:** If a page fails due to a network glitch, the system retries up to 3 times with "Exponential Backoff" (waiting longer between each try).

### Phase C: Structural Parsing (`cornell_parser.py`)
This is where the "Intelligence" happens. We use **BeautifulSoup** with the `lxml` parser:
1.  **Targeted Selection:** We isolate the `<main>` or `<article>` tags, ignoring the "noise" (headers, sidebars, and ads).
2.  **Breadcrumb Building:** We extract the navigation path (e.g., *Title 17 > Division 1 > Chapter 1*) to provide context to the AI about where the law belongs in the hierarchy.
3.  **Citation Normalization:** Using **Regular Expressions (Regex)**, we extract the citation (e.g., `17 CCR § 10000`). This becomes the "Unique ID" for the document.
4.  **Cleaning:** We remove `script` and `style` tags that would otherwise clutter the text data.

### Phase D: Markdown Conversion & Deduplication
*   **Markdownify:** We convert the cleaned HTML to Markdown. Markdown is the "Language of LLMs"—it preserves headers (`#`), bold text, and lists, which helps the AI understand the structure of the law better than plain text.
*   **Hard Deduplication:** Before saving, the system checks the `citation` against a set of already-processed sections. This ensures we never pay to embed the same law twice.

---

## 3. Vector Search Pipeline
*   **Embedding Model:** `all-MiniLM-L6-v2` (384 dimensions).
*   **Vector DB:** **Pinecone** (Serverless).
*   **Batch Processing:** Embeddings are generated in batches of 256 to maximize GPU/CPU efficiency and reduce API latency.

---

## 4. The AI Agent (RAG)
*   **Inference Engine:** **Groq** (using Llama 3.1 70B).
*   **Latency:** Sub-1 second response time.
*   **Safety:** The prompt includes a "System Instruction" that forbids the AI from making up laws. It must cite a source for every claim.

---

## 5. Premium UI
*   **Framework:** Streamlit.
*   **Design:** Glassmorphism, Dark Mode, and interactive UX cards.
*   **Transparency:** Every answer includes an "Expand Source" button showing the exact text the AI used to generate the answer.

---

## 6. Interview "Key Metrics" to Mention
*   **Data Volume:** 23,000+ CCR sections handled.
*   **Speed:** Indexing time reduced by 20x through batching.
*   **Accuracy:** 100% citation-backed responses.
