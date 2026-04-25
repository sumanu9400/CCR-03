import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
RAW_URLS_FILE = ROOT / "data" / "raw_urls.json"
SECTIONS_FILE = ROOT / "data" / "sections.jsonl"
FAILED_FILE = ROOT / "data" / "failed_urls.json"

def generate_coverage_report():
    print(f"Generating Coverage Report...\n")
    
    # Load discovered
    if not RAW_URLS_FILE.exists():
        print("Error: raw_urls.json not found")
        return
        
    with open(RAW_URLS_FILE, encoding="utf-8") as f:
        urls = json.load(f)
        discovered = set(u.get("url") if isinstance(u, dict) else u for u in urls)

    # Load extracted
    extracted = set()
    if SECTIONS_FILE.exists():
        with open(SECTIONS_FILE, encoding="utf-8") as f:
            for line in f:
                try:
                    obj = json.loads(line)
                    url = obj.get("source_url")
                    if url:
                        extracted.add(url)
                except Exception:
                    pass

    # Calculate missing
    missing = discovered - extracted
    
    # Account for permanent failures
    failed = set()
    if FAILED_FILE.exists():
        with open(FAILED_FILE, encoding="utf-8") as f:
            failed_data = json.load(f)
            failed = set(f["url"] for f in failed_data)

    missing_not_failed = missing - failed

    coverage_percent = (len(extracted) / len(discovered)) * 100 if discovered else 0

    report = {
        "total_discovered": len(discovered),
        "total_extracted": len(extracted),
        "missing": len(missing),
        "coverage_percent": round(coverage_percent, 2)
    }

    print(json.dumps(report, indent=2))
    
    # Save report
    out_path = ROOT / "reports" / "coverage_report.json"
    out_path.parent.mkdir(exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        
    print(f"\nReport saved to: {out_path}")

if __name__ == "__main__":
    generate_coverage_report()
