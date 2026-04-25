# CCR Compliance AI: Complete Build Plan

This document outlines the step-by-step roadmap for building the CCR Compliance RAG system. Use this to demonstrate your **System Design** and **Project Management** skills in an interview.

---

## Phase 1: Foundation & Infrastructure
*   **1.1. Tech Stack Selection:**
    *   Python 3.11+ (Backend Core)
    *   Pinecone (Vector DB for scalability)
    *   Groq / Llama 3.1 (High-speed inference)
    *   Streamlit (Rapid UI development)
*   **1.2. Environment Configuration:** 
    *   Set up `.env` for API keys.
    *   Created modular folder structure: `crawler/`, `extractor/`, `indexer/`, `agent/`.
*   **1.3. Dependency Management:** Installed `aiohttp`, `beautifulsoup4`, `sentence-transformers`, `pinecone-client`, `groq`.

---

## Phase 2: The Data Pipeline (Ingestion)
*   **2.1. URL Discovery:** Developed a recursive crawler to map the hierarchy of California regulations.
*   **2.2. Robust Extractor:**
    *   Built an `async` scraper using `aiohttp` to handle high-volume fetching.
    *   Implemented `asyncio.Semaphore` to manage rate limits.
*   **2.3. Semantic Parser:**
    *   Created a parsing engine to strip HTML noise.
    *   Normalized citations using Regex for data consistency.
    *   Converted raw text to Markdown to preserve document structure for the LLM.

---

## Phase 3: Vector Knowledge Base (The "Brain")
*   **3.1. Document Chunking:** Strategy to split long legal sections into manageable chunks (if necessary) while maintaining context.
*   **3.2. Embedding Generation:** 
    *   Used `all-MiniLM-L6-v2` for a balance of speed and semantic accuracy.
    *   Implemented **Batch Encoding** to process hundreds of sections per second.
*   **3.3. Pinecone Indexing:**
    *   Configured a serverless index.
    *   Mapped metadata (citation, URL, breadcrumbs) to each vector for precise retrieval.

---

## Phase 4: RAG & AI Agent Logic
*   **4.1. Semantic Search Engine:** Built the `retrieve.py` module to convert user queries into vectors and find top matches in Pinecone.
*   **4.2. Prompt Engineering:** 
    *   Designed a "System Prompt" that enforces legal compliance.
    *   Instructed the AI to *never* answer without a citation.
*   **4.3. LLM Integration:** Connected the pipeline to Groq for ultra-fast (LPU) generation, ensuring a "chat-like" experience.

---

## Phase 5: Premium Frontend (The "SaaS" Layer)
*   **5.1. UI Redesign:** Moved beyond standard Streamlit components using custom CSS/HTML.
    *   Implemented **Glassmorphism** and Dark Mode.
    *   Added smooth animations for a "Premium" feel.
*   **5.2. User Experience (UX):**
    *   Created "Suggestion Cards" for one-click searching.
    *   Added **Expandable Source Citations** to show the "Ground Truth" behind every answer.

---

## Phase 6: Validation & Optimization
*   **6.1. Accuracy Testing:** Manual verification of citations vs. the official CCR website.
*   **6.2. Performance Tuning:** 
    *   Optimized database query speeds.
    *   Improved the extraction script to handle edge cases (403 errors, empty pages).
*   **6.3. Documentation:** Created `PROJECT_EXPLAINER.md` and `EXTRACTION_ENGINE_DEEP_DIVE.md` for maintainability.
