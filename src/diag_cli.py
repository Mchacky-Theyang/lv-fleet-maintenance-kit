import argparse
import csv
import html
import json
import sys
from pathlib import Path

DATA_PATH = Path(__file__).parent.parent / "checklists" / "toyota_lv_fault_tree.json"

def load_fault_tree(path: Path = DATA_PATH) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def search_symptoms(data: dict, keyword: str) -> list[dict]:
    kw = keyword.lower().strip()
    return [
        item for item in data.get("categories", [])
        if kw in item["system"].lower() or kw in item["symptom"].lower()
    ]


def markdown_cell(value: str) -> str:
    escaped = html.escape(value, quote=False).replace("|", "&#124;")
    return "<br>".join(escaped.splitlines())


def export_handover(matches: list[dict], fmt: str, stream) -> None:
    header = ("System", "Symptom", "Step", "Check")
    rows = (
        (entry["system"], entry["symptom"], str(number), check)
        for entry in matches
        for number, check in enumerate(entry["checks"], start=1)
    )
    if fmt == "csv":
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    else:
        print("| " + " | ".join(header) + " |", file=stream)
        print("| --- | --- | --- | --- |", file=stream)
        for row in rows:
            print("| " + " | ".join(map(markdown_cell, row)) + " |", file=stream)


def main() -> None:
    parser = argparse.ArgumentParser(description="Search fleet checklists")
    parser.add_argument("--export", choices=["csv", "markdown"], help="Write handover rows to stdout")
    parser.add_argument("keyword", nargs="?", help="System or symptom to export")
    args = parser.parse_args()
    if args.export and not (args.keyword and args.keyword.strip()):
        parser.error("--export requires a keyword")
    if args.keyword and not args.export:
        parser.error("use --export csv or --export markdown with a keyword")

    data = load_fault_tree()
    if args.export:
        export_handover(search_symptoms(data, args.keyword), args.export, sys.stdout)
        return

    print("=== LV Fleet Diagnostics Toolkit ===")
    print("Supported:", ", ".join(data["fleet_scope"]))
    query = input("\nEnter system or symptom keyword (e.g., transmission, battery): ")
    matches = search_symptoms(data, query)

    if not matches:
        print("No matching fault entries found.")
        return

    for match in matches:
        print(f"\n[{match['system']}] {match['symptom']}")
        for idx, step in enumerate(match["checks"], start=1):
            print(f"  {idx}. {step}")

if __name__ == "__main__":
    main()
