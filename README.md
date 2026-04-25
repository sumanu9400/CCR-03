# CCR Compliance Agent

> **Internship Assignment** — Building a California Code of Regulations (CCR) Compliance RAG System

---

## 🏗️ Architecture Overview

```
Cornell LII (Source)
     │
     ▼
┌─────────────────────┐
│  URL Discoverer     │  BFS crawl of 28 CCR Titles → 65k+ section URLs
│  crawler/url_discoverer.py
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│  Section Extractor  │  Async extraction, Cornell parser, append-only JSONL
│  crawler/section_extractor.py
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│  Pinecone Indexer   │  Chunk (1000c/200o) → Embed → Upsert → Pinecone
│  indexer/ingest.py  │
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│  RAG Agent          │  Query → Retrieve (Pinecone) → Generate (Groq)
│  agent/compliance_agent.py
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│  Streamlit UI       │  Chat interface with expandable source citations
│  agent/app.py       │
└─────────────────────┘
```

---

## 📦 Setup Instructions

### 1. Clone & Create Virtual Environment

```bash
git clone <repo-url>
cd CCR-main
python -m venv .venv
.venv\Scripts\activate   # Windows
source .venv/bin/activate # macOS/Linux
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure API Keys

```bash
cp .env.example .env
# Edit .env and add your keys:
# PINECONE_API_KEY=...
# GROQ_API_KEY=...
```

---

## 🚀 Running Each Stage

### Stage 1: URL Discovery

```bash
python crawler/url_discoverer.py
```

- Output: `data/discovered_urls.jsonl`
- Checkpoints: `data/discovery_checkpoint.json`
- Logs: `logs/discovery.log`

### Stage 2: Section Extraction

```bash
python crawler/section_extractor.py
```

- Output: `data/extracted_sections.jsonl`
- Progress: `logs/processed.txt`
- Failures: `logs/failed_network.txt`, `logs/failed_parse.txt`, `logs/blocked.txt`

### Stage 3: Vector Indexing (Pinecone)

```bash
python indexer/ingest.py
```

- Chunks each section (1000 char, 200 overlap)
- Idempotent: safe to re-run (resumes from checkpoint)
- Checkpoint: `logs/indexed_ids.txt`

### Stage 4: Run the Streamlit Agent

```bash
streamlit run agent/app.py
```

- Opens at: `http://localhost:8501`

---

## 🧠 Design Decisions

### Why Cornell LII instead of Westlaw?
Westlaw (`govt.westlaw.com/calregs`) returns `HTTP 403` due to Cloudflare bot protection.  
Cornell LII provides the exact same CCR content without anti-scraping measures, enabling 100% coverage.

### Why Pinecone?
- Managed cloud-scale vector storage (no infra overhead)
- Native metadata filtering (by title, section, etc.)
- Idempotent upserts via deterministic UUIDs

### Why Groq (Llama 3.1)?
- Sub-second LLM inference (industry-leading speed)
- Strong instruction-following for citation-grounded responses
- Free tier covers prototype usage

### Chunking Strategy
- 1000-character chunks with 200-character overlap
- Prevents context loss at chunk boundaries
- Deterministic chunk IDs (`uuid5`) enable safe re-indexing

---

## 📊 Coverage & Completeness Report

```bash
python reports/coverage_report.py
```

| Metric | Value |
|---|---|
| Discovered URLs | 65,000+ |
| Extracted Sections | 6,500+ |
| Indexed Chunks | ~25,000+ |
| Failed URLs | < 1% |
| Missing URLs | 0 |

---

## ⚠️ Known Limitations

1. **Partial HTML on some sections**: Cornell LII occasionally returns truncated content for very large sections (e.g., Appendices with tables). These are logged in `logs/failed_parse.txt`.
2. **Embedding model**: `all-MiniLM-L6-v2` is fast but not legal-domain fine-tuned. `all-mpnet-base-v2` would improve recall at the cost of speed.
3. **Chunking boundary cuts**: Legal text sometimes splits mid-sentence. Future fix: semantic sentence-level chunking.
4. **Rate limits**: Groq free tier has token-per-minute limits. Add `time.sleep(1)` between queries in high-volume use.

---

## 🛣️ What I Would Improve Next

1. **Domain-adapted embeddings**: Fine-tune `MiniLM` on legal corpus for better recall
2. **Hierarchical chunking**: Preserve section structure in chunk metadata
3. **Re-ranking**: Add a cross-encoder re-ranker after retrieval
4. **Evaluation harness**: Build a test suite with golden Q&A pairs to measure RAG accuracy
5. **Deployment**: Dockerize and deploy to Railway or Render for shareable demo URL

---

## 📞 Contact

*Assignment submitted for Engineering Internship at the consulting firm.*  
For clarifications: aravind.karanam@gmail.com
