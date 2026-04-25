"""
rag_agent.py — CCR Compliance RAG Agent

Orchestrates: Query → Embed → Retrieve → Prompt → LLM → Validate → Respond

Usage (CLI):
    python agent/rag_agent.py --query "What are the water safety requirements for restaurants?"
    python agent/rag_agent.py --query "farm regulations" --title 3
    python agent/rag_agent.py --interactive
"""

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

logger = logging.getLogger("ccr.agent")
console = Console()


class CCRAgent:
    """
    RAG-based CCR compliance assistant.
    Supports Groq and OpenAI as LLM backends.
    """

    def __init__(self, qdrant_client=None):
        """
        Args:
            qdrant_client: Pre-initialized Qdrant client (required for in-memory mode).
                           If None, connects to Docker Qdrant.
        """
        try:
            from dotenv import load_dotenv
            load_dotenv(ROOT / ".env")
        except ImportError:
            pass

        self.llm_provider = os.getenv("LLM_PROVIDER", "groq").lower()
        self._qdrant_client = qdrant_client
        self._query_engine = None
        self._llm_client = None

        # Load prompt template
        template_path = Path(__file__).parent / "prompt_template.txt"
        self.prompt_template = template_path.read_text(encoding="utf-8")

    def _get_query_engine(self):
        if self._query_engine is None:
            from vector_db.query_engine import CCRQueryEngine
            if self._qdrant_client:
                self._query_engine = CCRQueryEngine.from_client(self._qdrant_client)
            else:
                self._query_engine = CCRQueryEngine()
        return self._query_engine

    def _get_llm_client(self):
        if self._llm_client is not None:
            return self._llm_client

        if self.llm_provider == "groq":
            from groq import Groq
            api_key = os.getenv("GROQ_API_KEY", "")
            if not api_key:
                raise ValueError("GROQ_API_KEY not set in .env")
            self._llm_client = Groq(api_key=api_key)

        elif self.llm_provider == "openai":
            from openai import OpenAI
            api_key = os.getenv("OPENAI_API_KEY", "")
            if not api_key:
                raise ValueError("OPENAI_API_KEY not set in .env")
            self._llm_client = OpenAI(api_key=api_key)

        else:
            raise ValueError(f"Unknown LLM provider: {self.llm_provider}")

        return self._llm_client

    def _call_llm(self, prompt: str) -> str:
        """Send prompt to LLM and return response text."""
        client = self._get_llm_client()

        if self.llm_provider == "groq":
            model = os.getenv("GROQ_MODEL", "llama3-70b-8192")
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,  # Low temp for factual accuracy
                max_tokens=2048,
            )
            return response.choices[0].message.content

        elif self.llm_provider == "openai":
            model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=2048,
            )
            return response.choices[0].message.content

        return ""

    def answer(
        self,
        query: str,
        title_filter: Optional[str] = None,
        k: int = 5,
    ) -> dict:
        """
        Full RAG pipeline: retrieve → prompt → respond → validate.

        Returns:
            {
                "query": str,
                "response": str,
                "retrieved_docs": list,
                "hallucination_check": dict,
                "quality": dict,
                "error": str (if any),
            }
        """
        from agent.reasoning_engine import (
            format_context_for_prompt,
            detect_hallucinations,
            score_response_quality,
        )

        logger.info(f"Processing query: {query[:80]}")

        # ── Step 0: Follow-up Clarification Check ─────────────────────────────
        query_lower = query.lower()
        if "regulations" in query_lower or "rules" in query_lower or "laws" in query_lower:
            if not any(word in query_lower for word in ["restaurant", "farm", "theater", "facility"]):
                return {
                    "query": query,
                    "response": "Can you specify the type of facility (restaurant, farm, theater)?",
                    "retrieved_docs": [],
                    "hallucination_check": {"hallucination_detected": False},
                    "quality": {"quality": "Clarification Required"}
                }

        # ── Step 1: Retrieve relevant chunks ───────────────────────────────────
        try:
            engine = self._get_query_engine()
            retrieved_docs = engine.search(query, k=k, title_filter=title_filter)
        except Exception as e:
            logger.error(f"Retrieval error: {e}")
            return {"query": query, "error": f"Retrieval failed: {e}", "retrieved_docs": []}

        if not retrieved_docs:
            return {
                "query": query,
                "response": "I could not find relevant CCR sections for your query. "
                            "Please try rephrasing or specifying a title number.",
                "retrieved_docs": [],
                "hallucination_check": {"hallucination_detected": False},
                "quality": {"quality": "N/A"},
            }

        # ── Step 2: Format context and build prompt ─────────────────────────────
        context_str = format_context_for_prompt(retrieved_docs, max_chars=4000)
        prompt = self.prompt_template.format(
            query=query,
            retrieved_docs=context_str,
        )

        # ── Step 3: Call LLM ────────────────────────────────────────────────────
        try:
            llm_response = self._call_llm(prompt)
        except Exception as e:
            logger.error(f"LLM error: {e}")
            return {
                "query": query,
                "error": f"LLM call failed: {e}",
                "retrieved_docs": retrieved_docs,
                "raw_context": context_str,
            }

        # ── Step 4: Validate and score ──────────────────────────────────────────
        hallucination_check = detect_hallucinations(llm_response, retrieved_docs)
        quality = score_response_quality(llm_response, hallucination_check)

        # ── Step 5: Force Formatting & Disclaimers ─────────────────────────────
        disclaimer = "[NOTICE] This is not legal advice. Consult a professional."
        if "legal advice" not in llm_response.lower() and disclaimer.lower() not in llm_response.lower():
            llm_response += f"\n\n**Disclaimer:**\n{disclaimer}"

        if hallucination_check["hallucination_detected"]:
            logger.warning(
                f"[WARNING] Hallucinated citations: {hallucination_check['hallucinated_citations']}"
            )

        return {
            "query": query,
            "response": llm_response,
            "retrieved_docs": retrieved_docs,
            "hallucination_check": hallucination_check,
            "quality": quality,
            "llm_provider": self.llm_provider,
        }


def run_cli():
    """Interactive CLI for the CCR agent."""
    parser = argparse.ArgumentParser(description="CCR Compliance Agent")
    parser.add_argument("--query", "-q", type=str, help="Compliance question to ask")
    parser.add_argument("--title", "-t", type=str, help="Restrict to specific CCR title number")
    parser.add_argument("--k", type=int, default=5, help="Number of context chunks to retrieve")
    parser.add_argument("--interactive", "-i", action="store_true", help="Interactive chat mode")
    args = parser.parse_args()

    agent = CCRAgent()

    def print_response(result: dict):
        if "error" in result:
            console.print(f"\n[red]X Error: {result['error']}[/red]")
            return

        # Response panel
        console.print(Panel(
            Markdown(result["response"]),
            title=f"[bold cyan]CCR Compliance Agent[/bold cyan]",
            border_style="cyan",
        ))

        # Quality badge
        quality = result.get("quality", {})
        q_label = quality.get("quality", "?")
        halluc = result.get("hallucination_check", {}).get("hallucination_detected", False)
        console.print(
            f"\n[dim]Quality: [green]{q_label}[/green] | "
            f"Hallucination: {'[red]YES [!] [/red]' if halluc else '[green]None detected [v][/green]'} | "
            f"Sources: {len(result.get('retrieved_docs', []))}[/dim]\n"
        )

    if args.interactive:
        console.print(Panel(
            "[bold cyan]CCR Compliance Agent — Interactive Mode[/bold cyan]\n"
            "Type your compliance question. Type 'exit' to quit.",
            border_style="cyan",
        ))
        while True:
            try:
                query = console.input("\n[bold green]You:[/bold green] ").strip()
            except (KeyboardInterrupt, EOFError):
                console.print("\n[yellow]Goodbye![/yellow]")
                break

            if query.lower() in ("exit", "quit", "q"):
                console.print("[yellow]Goodbye![/yellow]")
                break
            if not query:
                continue

            result = agent.answer(query, title_filter=args.title, k=args.k)
            print_response(result)

    elif args.query:
        result = agent.answer(args.query, title_filter=args.title, k=args.k)
        print_response(result)
    else:
        parser.print_help()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_cli()
