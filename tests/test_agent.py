import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from agent.rag_agent import CCRAgent

def run_tests():
    agent = CCRAgent()
    
    with open(ROOT / "tests" / "sample_queries.json", "r", encoding="utf-8") as f:
        queries = json.load(f)
        
    results = []
    
    import re
    print("Testing Agent Capabilities...\n")
    for q in queries:
        print(f"Query: {q}")
        res = agent.answer(q)
        
        hallucination = res.get("hallucination_check", {}).get("hallucination_detected", False)
        
        # Mock heuristic for retrieval relevance (1-5) based on returned sources & hallucination
        retrieval_count = len(res.get("retrieved_docs", []))
        if retrieval_count == 0:
            r_score = 1
        elif hallucination:
            r_score = 3
        else:
            r_score = min(5, max(1, retrieval_count + 2))
            
        # Check citation logic format
        citations_correct = bool(re.search(r"CCR §", res.get("response", "")))
        
        simple_res = {
            "query": q,
            "retrieval_score": r_score,
            "citations_correct": citations_correct,
            "hallucination": hallucination
        }
        results.append(simple_res)
        print(f"-> Score: {r_score}/5 | Citations OK: {citations_correct} | Hallucination: {hallucination}")
        print("-" * 50)
        
    avg_score = sum(r["retrieval_score"] for r in results) / len(results) if results else 0
    h_rate = sum(1 for r in results if r["hallucination"]) / len(results) if results else 0
    
    final_output = {
        "summary": {
            "avg_retrieval_score": round(avg_score, 2),
            "hallucination_rate": f"{round(h_rate * 100, 2)}%"
        },
        "details": results
    }
        
    out_path = ROOT / "tests" / "results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(final_output, f, indent=2)
        
    print(f"\nFinal Summary: {final_output['summary']}")
    print(f"Saved test results to {out_path}")

if __name__ == "__main__":
    run_tests()
