"""19_reproduction_check.py — table: does the workflow re-run reproduce the original results?

Usage: uv run --with openpyxl python src/19_reproduction_check.py
Writes results/workflow/reproduction_check.md (refused if it exists). Reads only.

Compares, file by file:
  - results/workflow/{recall_accuracy,recall_rules,allocation_scores}.md with the same files in results/ (bytes)
  - data/derived/outcomes_workflow/*.csv with data/derived/outcomes/*.csv (bytes; same set of file names)
  - results/workflow/verification.xlsx with results/verification_with_live2.xlsx (every cell value or formula, every
    sheet; the .xlsx bytes differ by save time, so cells are compared instead)
"""

import hashlib
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "workflow" / "reproduction_check.md"
TABLES = ["recall_accuracy.md", "recall_rules.md", "allocation_scores.md"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


def cells(p: Path) -> dict:
    wb = load_workbook(p)
    return {(ws.title, c.coordinate): c.value for ws in wb.worksheets for row in ws.iter_rows() for c in row
            if c.value is not None}


def main() -> None:
    if OUT.exists():
        sys.exit(f"ERROR: {OUT} exists; not overwriting")
    lines = ["# Reproduction check (workflow run)", "",
             "Made by `src/19_reproduction_check.py`. The workflow re-ran `07_recall_score.py`, `08_recall_rules.py`, "
             "`09_score_allocations.py` and `12_verification_workbook.py` from the committed replies and raw prices, "
             "writing to `results/workflow/` and `data/derived/outcomes_workflow/`. Each output is compared with the "
             "original.", "", "## Tables", "", "| file | original sha256 (first 12) | workflow sha256 (first 12) | "
             "identical |", "|---|---|---|---|"]
    n_ok = n_all = 0
    for t in TABLES:
        a, b = ROOT / "results" / t, ROOT / "results" / "workflow" / t
        same = a.read_bytes() == b.read_bytes()
        n_ok, n_all = n_ok + same, n_all + 1
        lines.append(f"| {t} | {sha(a)} | {sha(b)} | {'yes' if same else 'NO'} |")
        print(f"{t}: identical={same}")

    orig = sorted((ROOT / "data" / "derived" / "outcomes").glob("*.csv"))
    wf = sorted((ROOT / "data" / "derived" / "outcomes_workflow").glob("*.csv"))
    names_o, names_w = {p.name for p in orig}, {p.name for p in wf}
    print(f"outcome files: {len(orig)} original, {len(wf)} workflow; only in one: {sorted(names_o ^ names_w)}")
    lines += ["", "## Outcome files (data/derived/outcomes vs data/derived/outcomes_workflow)", "",
              f"{len(orig)} original files, {len(wf)} workflow files; file names only in one folder: "
              f"{sorted(names_o ^ names_w) or 'none'}.", "", "| file | identical |", "|---|---|"]
    for p in orig:
        q = ROOT / "data" / "derived" / "outcomes_workflow" / p.name
        same = q.exists() and p.read_bytes() == q.read_bytes()
        n_ok, n_all = n_ok + same, n_all + 1
        lines.append(f"| {p.name} | {'yes' if same else 'NO'} |")

    a, b = ROOT / "results" / "verification_with_live2.xlsx", ROOT / "results" / "workflow" / "verification.xlsx"
    ca, cb = cells(a), cells(b)
    diff = sorted(k for k in set(ca) | set(cb) if ca.get(k) != cb.get(k))
    print(f"workbook: {len(ca)} non-empty cells original, {len(cb)} workflow, {len(diff)} differ")
    same = not diff
    n_ok, n_all = n_ok + same, n_all + 1
    lines += ["", "## Verification workbook", "",
              "results/verification_with_live2.xlsx vs results/workflow/verification.xlsx, compared cell by cell "
              "(stored value or formula) on every sheet.", "",
              f"- non-empty cells: {len(ca)} original, {len(cb)} workflow",
              f"- cells that differ: {len(diff)}" + (f" (first 10: {diff[:10]})" if diff else ""),
              "- the workflow copy was recalculated outside Excel (formulas package): 609 of 609 checks passed"
              " (workflow step 4, not re-run here)."]
    lines += ["", "## Summary", "", f"{n_ok} of {n_all} compared items identical."]
    OUT.write_text("\n".join(lines) + "\n")
    print(f"wrote {OUT}: {n_ok} of {n_all} identical")


if __name__ == "__main__":
    main()
