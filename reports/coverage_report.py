"""
coverage_report.py — CCR Crawl Coverage Report Generator

Generates a comprehensive report showing:
  - Total URLs discovered vs extracted
  - Per-title breakdown
  - Failed URL analysis
  - Quality distribution

Usage:
    python reports/coverage_report.py
    python reports/coverage_report.py --output reports/coverage_report.json
"""

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"
REPORTS_DIR = ROOT / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

console = Console()


def load_json(path: Path) -> list | dict:
    if not path.exists():
        console.print(f"[yellow]⚠️  File not found: {path}[/yellow]")
        return [] if "urls" in str(path) or path.suffix == "l" else {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_jsonl(path: Path) -> list:
    if not path.exists():
        console.print(f"[yellow]⚠️  File not found: {path}[/yellow]")
        return []
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except:
                    pass
    return rows


def generate_report() -> dict:
    """Build the full coverage report."""

    # ── Load data ──────────────────────────────────────────────────────────────
    raw_urls = load_json(DATA_DIR / "raw_urls.json")
    sections = load_jsonl(DATA_DIR / "sections.jsonl")
    failed_urls = load_json(DATA_DIR / "failed_urls.json")

    # ── URL Discovery Stats ────────────────────────────────────────────────────
    total_discovered = len(raw_urls)
    by_type = defaultdict(int)
    for u in raw_urls:
        by_type[u.get("type", "unknown")] += 1

    # ── Extraction Stats ───────────────────────────────────────────────────────
    total_extracted = len(sections)
    by_title = defaultdict(list)
    status_counts = defaultdict(int)
    word_count_total = 0

    for s in sections:
        title = s.get("title_number", "Unknown")
        by_title[title].append(s)
        status_counts[s.get("extraction_status", "unknown")] += 1
        word_count_total += s.get("word_count", 0)

    # ── Failed URL Stats ───────────────────────────────────────────────────────
    total_failed = len(failed_urls)
    failure_reasons = defaultdict(int)
    for f in failed_urls:
        failure_reasons[f.get("reason", "unknown")] += 1

    # ── Coverage Calculation ───────────────────────────────────────────────────
    coverage_pct = (total_extracted / total_discovered * 100) if total_discovered > 0 else 0

    # ── Per-title table ────────────────────────────────────────────────────────
    title_summary = {}
    for title, secs in sorted(by_title.items(), key=lambda x: x[0].zfill(3)):
        complete = sum(1 for s in secs if s.get("extraction_status") == "complete")
        partial = sum(1 for s in secs if s.get("extraction_status") == "partial")
        words = sum(s.get("word_count", 0) for s in secs)
        title_name = secs[0].get("title_name", "") if secs else ""
        title_summary[title] = {
            "title_name": title_name,
            "sections_extracted": len(secs),
            "complete": complete,
            "partial": partial,
            "total_words": words,
        }

    report = {
        "generated_at": datetime.utcnow().isoformat(),
        "summary": {
            "total_urls_discovered": total_discovered,
            "total_sections_extracted": total_extracted,
            "failed_urls": total_failed,
            "coverage_percent": round(coverage_pct, 1),
            "missing": total_discovered - total_extracted - total_failed,
            "total_words_indexed": word_count_total,
            "avg_words_per_section": round(word_count_total / total_extracted, 0) if total_extracted else 0,
        },
        "url_types": dict(by_type),
        "extraction_quality": dict(status_counts),
        "failure_reasons": dict(failure_reasons),
        "per_title": title_summary,
    }

    return report


def print_report(report: dict):
    """Pretty-print the coverage report to terminal."""

    s = report["summary"]

    console.print(Panel(
        f"""[bold cyan]CCR Compliance Agent — Coverage Report[/bold cyan]
[dim]{report['generated_at']}[/dim]

[bold]📊 Overview[/bold]
  Total URLs Discovered  : [cyan]{s['total_urls_discovered']:,}[/cyan]
  Sections Extracted     : [green]{s['total_sections_extracted']:,}[/green]
  Failed URLs            : [red]{s['failed_urls']:,}[/red]
  Missing (not tried)    : [yellow]{s['missing']:,}[/yellow]
  
[bold]📈 Coverage[/bold]
  Coverage Rate          : [{'green' if s['coverage_percent'] >= 80 else 'yellow'}]{s['coverage_percent']}%[/]
  Total Words Indexed    : [cyan]{s['total_words_indexed']:,}[/cyan]
  Avg Words/Section      : [cyan]{s['avg_words_per_section']:.0f}[/cyan]""",
        border_style="cyan",
        expand=False,
    ))

    # Per-title table
    if report.get("per_title"):
        table = Table(
            title="[bold]Per-Title Breakdown[/bold]",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold cyan",
        )
        table.add_column("Title", style="bold")
        table.add_column("Name", max_width=30)
        table.add_column("Sections", justify="right")
        table.add_column("Complete", justify="right", style="green")
        table.add_column("Partial", justify="right", style="yellow")
        table.add_column("Words", justify="right")

        for title, data in sorted(report["per_title"].items(), key=lambda x: x[0].zfill(3)):
            table.add_row(
                title,
                data["title_name"][:30],
                str(data["sections_extracted"]),
                str(data["complete"]),
                str(data["partial"]),
                f"{data['total_words']:,}",
            )

        console.print(table)

    # Failure reasons
    if report.get("failure_reasons"):
        console.print("\n[bold]❌ Failure Reasons[/bold]")
        for reason, count in report["failure_reasons"].items():
            console.print(f"   {reason}: [red]{count}[/red]")

    # Quality distribution
    if report.get("extraction_quality"):
        console.print("\n[bold]🎯 Extraction Quality Distribution[/bold]")
        for status, count in report["extraction_quality"].items():
            color = "green" if status == "complete" else "yellow" if status == "partial" else "red"
            console.print(f"   {status}: [{color}]{count}[/{color}]")


def main():
    parser = argparse.ArgumentParser(description="CCR Coverage Report Generator")
    parser.add_argument("--output", type=str, help="Save JSON report to file")
    args = parser.parse_args()

    console.print("\n[bold cyan]Generating coverage report...[/bold cyan]\n")
    report = generate_report()
    print_report(report)

    # Save JSON
    output_path = args.output or str(REPORTS_DIR / f"coverage_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    console.print(f"\n[green]✅ Report saved to: {output_path}[/green]")


if __name__ == "__main__":
    main()
