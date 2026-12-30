import csv
import io
import subprocess
import sys
from pathlib import Path

from src.diag_cli import export_handover, load_fault_tree, search_symptoms

def test_load_fault_tree_contains_categories():
    data = load_fault_tree()
    assert "fleet_scope" in data
    assert len(data["categories"]) >= 2

def test_search_symptoms_matches_transmission():
    data = load_fault_tree()
    results = search_symptoms(data, "reverse")
    assert len(results) == 1
    assert results[0]["system"] == "Manual Transmission"

def test_search_symptoms_returns_empty_on_no_match():
    data = load_fault_tree()
    assert search_symptoms(data, "nonexistent_fault_xyz") == []


def run_export(fmt, query):
    cli = Path(__file__).resolve().parents[1] / "src" / "diag_cli.py"
    return subprocess.run(
        [sys.executable, str(cli), "--export", fmt, query],
        input="", capture_output=True, text=True, check=True,
    ).stdout


def test_csv_exports_only_matching_checks_in_order():
    match = search_symptoms(load_fault_tree(), "reverse")[0]
    rows = list(csv.DictReader(io.StringIO(run_export("csv", "reverse"))))
    assert rows == [
        {"System": match["system"], "Symptom": match["symptom"],
         "Step": str(index), "Check": step}
        for index, step in enumerate(match["checks"], start=1)
    ]


def test_empty_export_still_has_column_names():
    assert run_export("csv", "no_such_entry").splitlines() == ["System,Symptom,Step,Check"]
    assert run_export("markdown", "no_such_entry").splitlines() == [
        "| System | Symptom | Step | Check |",
        "| --- | --- | --- | --- |",
    ]


def test_export_preserves_punctuation_and_multiline_checks():
    entry = {
        "system": "A | B",
        "symptom": 'Label "C", <D>',
        "checks": ["line 1\nline 2", "é"],
    }
    out = io.StringIO()
    export_handover([entry], "csv", out)
    assert list(csv.reader(io.StringIO(out.getvalue())))[1] == [
        "A | B", 'Label "C", <D>', "1", "line 1\nline 2"
    ]

    out = io.StringIO()
    export_handover([entry], "markdown", out)
    assert out.getvalue().splitlines()[2:] == [
        '| A &#124; B | Label "C", &lt;D&gt; | 1 | line 1<br>line 2 |',
        '| A &#124; B | Label "C", &lt;D&gt; | 2 | é |',
    ]
