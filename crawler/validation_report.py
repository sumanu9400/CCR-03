import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"
RAW_URLS_FILE = DATA_DIR / "raw_urls.json"
SECTIONS_FILE = DATA_DIR / "sections.jsonl"

def generate_validation_report():
    print("Generating Title-Level Validation Report...\n")

    if not RAW_URLS_FILE.exists():
        print("Error: raw_urls.json not found")
        return

    # Count expected per title
    expected_counts = {}
    with open(RAW_URLS_FILE, encoding="utf-8") as f:
        urls = json.load(f)
        for u in urls:
            if not isinstance(u, dict) or u.get("type") != "section":
                continue
            title = f"Title {u.get('title_number', 'Unknown')}"
            expected_counts[title] = expected_counts.get(title, 0) + 1

    # Count extracted per title
    extracted_counts = {}
    if SECTIONS_FILE.exists():
        with open(SECTIONS_FILE, encoding="utf-8") as f:
            for line in f:
                try:
                    obj = json.loads(line)
                    title = f"Title {obj.get('title_number', 'Unknown')}"
                    extracted_counts[title] = extracted_counts.get(title, 0) + 1
                except Exception:
                    pass

    # Compare
    report = {}
    for title, expected in expected_counts.items():
        extracted = extracted_counts.get(title, 0)
        report[title] = {
            "expected_sections": expected,
            "extracted_sections": extracted,
            "missing": expected - extracted
        }

    print(json.dumps(report, indent=2))

    out_path = ROOT / "reports" / "validation_report.json"
    out_path.parent.mkdir(exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"\nReport saved to: {out_path}")

if __name__ == "__main__":
    generate_validation_report()
