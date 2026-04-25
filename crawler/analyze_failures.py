import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"
FAILED_FILE = DATA_DIR / "failed_urls.json"
ANALYSIS_FILE = DATA_DIR / "failure_analysis.json"

def perform_failure_analysis():
    print("Performing Failure Root Cause Analysis...\n")

    if not FAILED_FILE.exists():
        print("No failures to analyze!")
        return

    with open(FAILED_FILE, encoding="utf-8") as f:
        failed_urls = json.load(f)

    analysis = {
        "timeouts": 0,
        "404_errors": 0,
        "parsing_errors": 0,
        "unknown": 0
    }

    for err in failed_urls:
        reason = str(err.get("reason", "")).lower()
        if "timeout" in reason:
            analysis["timeouts"] += 1
        elif "404" in reason or "not found" in reason:
            analysis["404_errors"] += 1
        elif "parse" in reason or "extract" in reason:
            analysis["parsing_errors"] += 1
        else:
            analysis["unknown"] += 1

    print(json.dumps(analysis, indent=2))

    ANALYSIS_FILE.parent.mkdir(exist_ok=True)
    with open(ANALYSIS_FILE, "w", encoding="utf-8") as f:
        json.dump(analysis, f, indent=2)

    print(f"\nSaved failure analysis to: {ANALYSIS_FILE}")

if __name__ == "__main__":
    perform_failure_analysis()
