"""
app.py — CCR Compliance Agent Flask REST API

Endpoints:
    POST /query      - Submit a compliance question
    GET  /health     - Health check
    GET  /stats      - Coverage + vector DB stats

Usage:
    python api/app.py
    python api/app.py --port 5001
"""

import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

# ── Logging ────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(ROOT / "logs" / "api.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("ccr.api")

# ── Flask App ──────────────────────────────────────────────────────────────────
app = Flask(
    __name__,
    static_folder=str(ROOT / "frontend" / "dist"),
    static_url_path="/"
)
CORS(app)

# Global agent instance (lazy-loaded)
_agent = None
_qdrant_client = None


def get_agent():
    """Lazy-load the CCR agent."""
    global _agent, _qdrant_client

    if _agent is None:
        from agent.rag_agent import CCRAgent

        # Check if we need to index first (in-memory mode)
        qdrant_mode = os.getenv("QDRANT_MODE", "memory")
        if qdrant_mode == "memory":
            sections_file = ROOT / "data" / "sections.jsonl"
            if sections_file.exists():
                logger.info("Loading and indexing data for in-memory Qdrant...")
                from vector_db.indexer import run_indexing
                _qdrant_client = run_indexing()
            else:
                logger.warning("No sections.jsonl found — agent will have no CCR data")
                from qdrant_client import QdrantClient
                _qdrant_client = QdrantClient(":memory:")

        _agent = CCRAgent(qdrant_client=_qdrant_client)
        logger.info("CCR Agent initialized successfully")

    return _agent


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.before_request
def log_request():
    logger.info(f"→ {request.method} {request.path} | IP: {request.remote_addr}")


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    return jsonify({
        "status": "ok",
        "service": "CCR Compliance Agent",
        "timestamp": datetime.utcnow().isoformat(),
        "llm_provider": os.getenv("LLM_PROVIDER", "groq"),
        "qdrant_mode": os.getenv("QDRANT_MODE", "memory"),
    })


@app.route("/query", methods=["POST"])
def query():
    """
    Submit a compliance question to the CCR RAG agent.

    Request body:
        {
            "question": "What are the restaurant water safety requirements?",
            "title_filter": "17",   // optional
            "k": 5                  // optional, number of context chunks
        }

    Response:
        {
            "query": str,
            "response": str,
            "retrieved_docs": [...],
            "hallucination_check": {...},
            "quality": {...},
            "processing_time_ms": int
        }
    """
    data = request.get_json(silent=True) or {}
    question = data.get("question", "").strip()

    if not question:
        return jsonify({"error": "Missing 'question' field in request body"}), 400

    title_filter = data.get("title_filter", None)
    k = min(int(data.get("k", 5)), 10)  # Cap at 10

    start_time = time.time()

    try:
        agent = get_agent()
        result = agent.answer(question, title_filter=title_filter, k=k)
    except Exception as e:
        logger.error(f"Agent error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500

    result["processing_time_ms"] = int((time.time() - start_time) * 1000)

    # Remove raw embeddings from response (too large)
    for doc in result.get("retrieved_docs", []):
        doc.pop("embedding", None)

    logger.info(
        f"Query processed | time={result['processing_time_ms']}ms | "
        f"quality={result.get('quality', {}).get('quality', '?')}"
    )

    return jsonify(result)


@app.route("/stats", methods=["GET"])
def stats():
    """Return coverage stats and vector DB info."""
    data_dir = ROOT / "data"
    logs_dir = ROOT / "logs"

    result = {
        "timestamp": datetime.utcnow().isoformat(),
        "data": {},
        "vector_db": {},
        "coverage": {},
    }

    # Count sections in JSONL
    sections_file = data_dir / "sections.jsonl"
    if sections_file.exists():
        section_count = 0
        partial_count = 0
        failed_extract = 0
        titles_seen = set()

        with open(sections_file, encoding="utf-8") as f:
            for line in f:
                try:
                    obj = json.loads(line)
                    section_count += 1
                    if obj.get("extraction_status") == "partial":
                        partial_count += 1
                    t = obj.get("title_number", "")
                    if t:
                        titles_seen.add(t)
                except:
                    failed_extract += 1

        result["data"]["total_sections_extracted"] = section_count
        result["data"]["partial_extractions"] = partial_count
        result["data"]["titles_found"] = sorted(list(titles_seen))
        result["data"]["titles_count"] = len(titles_seen)

    # Count discovered URLs
    raw_urls_file = data_dir / "raw_urls.json"
    if raw_urls_file.exists():
        with open(raw_urls_file, encoding="utf-8") as f:
            urls = json.load(f)
        result["data"]["total_urls_discovered"] = len(urls)

    # Count failed URLs
    failed_file = data_dir / "failed_urls.json"
    if failed_file.exists():
        with open(failed_file, encoding="utf-8") as f:
            failed = json.load(f)
        result["data"]["failed_urls"] = len(failed)

    # Coverage percentage
    total = result["data"].get("total_urls_discovered", 0)
    extracted = result["data"].get("total_sections_extracted", 0)
    if total > 0:
        result["coverage"]["percent"] = round((extracted / total) * 100, 1)
        result["coverage"]["extracted"] = extracted
        result["coverage"]["total_discovered"] = total
        result["coverage"]["missing"] = total - extracted

    # Vector DB stats
    try:
        agent = get_agent()
        engine = agent._get_query_engine()
        result["vector_db"] = engine.collection_stats()
    except Exception as e:
        result["vector_db"] = {"error": str(e)}

    return jsonify(result)


@app.route("/", defaults={'path': ''})
@app.route("/<path:path>", methods=["GET"])
def serve(path):
    """Serve the compiled React frontend."""
    if path != "" and os.path.exists(os.path.join(app.static_folder, path)):
        return send_from_directory(app.static_folder, path)
    return send_from_directory(app.static_folder, "index.html")


def main():
    parser = argparse.ArgumentParser(description="CCR Compliance Agent API")
    parser.add_argument("--port", type=int, default=int(os.getenv("FLASK_PORT", 5000)))
    parser.add_argument("--debug", action="store_true", default=os.getenv("FLASK_DEBUG", "true").lower() == "true")
    args = parser.parse_args()

    print(f"""
--------------------------------------------------
        CCR Compliance Agent API v1.0             
                                                  
  Health : http://localhost:{args.port}/health      
  Query  : POST http://localhost:{args.port}/query  
  Stats  : http://localhost:{args.port}/stats       
--------------------------------------------------
""")

    app.run(
        host="0.0.0.0",
        port=args.port,
        debug=args.debug,
        use_reloader=False
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
