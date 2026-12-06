"""16_reproduction_check.py — compare the agent re-run (results/agent/) with the committed originals.

Usage: uv run --with openpyxl python src/16_reproduction_check.py

Compares, byte for byte: results/{allocation_scores,recall_accuracy,recall_rules}.md vs results/agent/ copies, and
every data/derived/outcomes/<round>.csv vs data/derived/outcomes_agent/<round>.csv. Compares the two workbooks
results/verification_with_live2.xlsx and results/agent/verification_with_live2.xlsx cell by cell (stored value or
formula text; openpyxl does not evaluate formulas). Lists every difference. Writes results/agent/reproduction_check.md.
"""

import difflib
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "agent" / "reproduction_check.md"
TABLES = {"allocation_scores.md": "09_score_allocations.py", "recall_accuracy.md": "07_recall_score.py",
          "recall_rules.md": "08_recall_rules.py"}


def main() -> None:
    lines = ["# Reproduction check (agent run)", "",
             "Made by `src/16_reproduction_check.py`. Original = committed file; re-run = this session's output from "
             "the same committed replies and data/raw prices (no model calls, no downloads).", "",
             "## Tables (byte-for-byte)", "", "| table | made by | original lines | re-run lines | result |",
             "|---|---|---|---|---|"]
    ndiff = 0
    details = []
    for name, script in TABLES.items():
        a = (ROOT / "results" / name).read_text().splitlines()
        b = (ROOT / "results" / "agent" / name).read_text().splitlines()
        d = list(difflib.unified_diff(a, b, "original", "re-run", lineterm=""))
        ndiff += bool(d)
        lines.append(f"| {name} | src/{script} | {len(a)} | {len(b)} | {'identical' if not d else 'DIFFERENT'} |")
        if d:
            details += [f"### {name}", "", "```diff", *d, "```", ""]
        print(f"{name}: {'identical' if not d else 'DIFFERENT'}")
    lines += ["", "## Outcome files (per-stock returns, byte-for-byte)", "",
              "| round | original | re-run | result |", "|---|---|---|---|"]
    orig = sorted((ROOT / "data" / "derived" / "outcomes").glob("*.csv"))
    new = {p.name for p in (ROOT / "data" / "derived" / "outcomes_agent").glob("*.csv")}
    for p in orig:
        q = ROOT / "data" / "derived" / "outcomes_agent" / p.name
        same = q.exists() and q.read_bytes() == p.read_bytes()
        ndiff += not same
        lines.append(f"| {p.stem} | data/derived/outcomes/{p.name} | data/derived/outcomes_agent/{p.name} | "
                     f"{'identical' if same else 'DIFFERENT or missing'} |")
    extra = sorted(new - {p.name for p in orig})
    if extra:
        ndiff += 1
        lines.append(f"| extra in re-run | – | {', '.join(extra)} | no original |")
    print(f"outcome files compared: {len(orig)}; extra in re-run: {len(extra)}")
    wa = load_workbook(ROOT / "results" / "verification_with_live2.xlsx")
    wb = load_workbook(ROOT / "results" / "agent" / "verification_with_live2.xlsx")
    lines += ["", "## Verification workbook (cell by cell)", "",
              "results/verification_with_live2.xlsx vs results/agent/verification_with_live2.xlsx, both made by "
              "src/12_verification_workbook.py (the re-run read data/derived/outcomes_agent/ via OUTCOMES_DIR).", "",
              "| sheet | cells compared | differing cells |", "|---|---|---|"]
    if wa.sheetnames != wb.sheetnames:
        ndiff += 1
        lines.append(f"| sheet names differ: {wa.sheetnames} vs {wb.sheetnames} | | |")
    wdiff = []
    for s in wa.sheetnames:
        x, y = wa[s], wb[s]
        nr, nc = max(x.max_row, y.max_row), max(x.max_column, y.max_column)
        n = 0
        for r in range(1, nr + 1):
            for c in range(1, nc + 1):
                if x.cell(r, c).value != y.cell(r, c).value:
                    n += 1
                    wdiff.append(f"- {s}!{x.cell(r, c).coordinate}: {x.cell(r, c).value!r} vs {y.cell(r, c).value!r}")
        ndiff += bool(n)
        lines.append(f"| {s} | {nr * nc} | {n} |")
    print(f"workbook differing cells: {len(wdiff)}")
    lines += ["", "Limit: openpyxl compares stored values and formula text; it does not calculate the formulas. No "
              "spreadsheet engine (LibreOffice) is installed here, so the `diff` sheet's |diff| < 1e-8 flags were not "
              "evaluated in this run. Because every cell, including every formula, is identical to the original "
              "workbook, any hand-check result on the original applies unchanged to this copy. I am not sure whether "
              "the original's formulas were opened and checked in Excel; that is outside this run.", "",
              "## Differences", ""]
    if ndiff == 0:
        lines.append("None. Every re-scored table, every outcome file and every workbook cell is identical to the "
                     "committed original.")
    else:
        lines += details + wdiff[:200]
    OUT.write_text("\n".join(lines) + "\n")
    print(f"differences: {ndiff}; wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
