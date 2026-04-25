"""
agent/compliance_agent.py
-------------------------
Groq-powered CCR Compliance Agent.
- Retrieves relevant CCR sections via Pinecone
- Generates citation-grounded compliance advice using Llama 3.1
- Never hallucinates: grounded strictly in retrieved context
"""

import os
import logging
from groq import Groq
from dotenv import load_dotenv
from agent.retrieve import CCRRetriever

load_dotenv()

log = logging.getLogger(__name__)

GROQ_MODEL   = "llama-3.1-8b-instant"   # or llama-3.1-70b-versatile for higher quality
MAX_TOKENS   = 1024
TEMPERATURE  = 0.1   # Low temp = factual, deterministic answers

SYSTEM_PROMPT = """You are the CCR Compliance Intelligence Agent, an expert advisor on the California Code of Regulations (CCR).

Your responsibilities:
1. Analyze facility operator questions about regulatory compliance
2. Cite SPECIFIC CCR sections (e.g., "17 CCR § 1234") for EVERY claim you make
3. Explain WHY each section applies to the user's specific situation
4. Ask clarifying follow-up questions if the query is ambiguous
5. Never hallucinate — only use information from the provided context sections
6. Structure your answer clearly with section headers

MANDATORY DISCLAIMER: Always end every response with:
"⚠️ DISCLAIMER: This is not legal advice. Consult a licensed attorney for compliance decisions."

If the provided context does not contain sufficient information to answer the question, explicitly state:
"The retrieved sections do not contain enough information to fully answer this question. Please consult the full CCR or a compliance attorney."
"""


class ComplianceAgent:
    def __init__(self, top_k: int = 10):
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise EnvironmentError("GROQ_API_KEY not found in environment.")

        self.client    = Groq(api_key=api_key)
        self.retriever = CCRRetriever(top_k=top_k)
        log.info("ComplianceAgent initialized.")

    def _build_context(self, results: list[dict]) -> str:
        """Build structured context string from retrieved chunks."""
        if not results:
            return "No relevant CCR sections found."

        parts = []
        for i, r in enumerate(results, 1):
            parts.append(
                f"[{i}] {r['citation']} — {r['title']}\n"
                f"    Relevance Score: {r['score']}\n"
                f"    Source: {r['source_url']}\n"
                f"    Content:\n{r['content']}\n"
            )
        return "\n".join(parts)

    def answer(self, question: str) -> dict:
        """Full RAG pipeline: retrieve → build context → generate answer."""
        log.info(f"Processing question: {question!r}")

        # 1. Retrieve
        results = self.retriever.retrieve(question)

        # 2. Build context
        context = self._build_context(results)

        # 3. Build user message
        user_message = f"""
User Query: {question}

Retrieved CCR Context:
{context}

Based ONLY on the above retrieved CCR sections, provide a comprehensive compliance analysis.
"""

        # 4. Call Groq LLM with retry
        for attempt in range(3):
            try:
                response = self.client.chat.completions.create(
                    model=GROQ_MODEL,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user",   "content": user_message}
                    ],
                    temperature=TEMPERATURE,
                    max_tokens=MAX_TOKENS
                )
                answer_text = response.choices[0].message.content
                break
            except Exception as e:
                log.warning(f"Groq attempt {attempt+1} failed: {e}")
                if attempt == 2:
                    answer_text = f"⚠️ LLM temporarily unavailable. Retrieved sections:\n{context}"

        return {
            "question":   question,
            "answer":     answer_text,
            "sources":    results,
            "model":      GROQ_MODEL,
            "chunks_used": len(results)
        }


# ── CLI test ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import json
    logging.basicConfig(level=logging.INFO)

    agent = ComplianceAgent()
    result = agent.answer("What CCR sections apply to a restaurant in California?")

    print("\n" + "="*70)
    print("QUESTION:", result["question"])
    print("="*70)
    print(result["answer"])
    print("="*70)
    print(f"\nSources used: {result['chunks_used']} chunks")
    for s in result["sources"][:3]:
        print(f"  • {s['citation']} (score={s['score']})")
