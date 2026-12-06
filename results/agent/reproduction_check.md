# Reproduction check (agent run)

Made by `src/16_reproduction_check.py`. Original = committed file; re-run = this session's output from the same committed replies and data/raw prices (no model calls, no downloads).

## Tables (byte-for-byte)

| table | made by | original lines | re-run lines | result |
|---|---|---|---|---|
| allocation_scores.md | src/09_score_allocations.py | 52 | 52 | identical |
| recall_accuracy.md | src/07_recall_score.py | 50 | 50 | identical |
| recall_rules.md | src/08_recall_rules.py | 62 | 62 | identical |

## Outcome files (per-stock returns, byte-for-byte)

| round | original | re-run | result |
|---|---|---|---|
| 2024-12-31 | data/derived/outcomes/2024-12-31.csv | data/derived/outcomes_agent/2024-12-31.csv | identical |
| 2025-01-31 | data/derived/outcomes/2025-01-31.csv | data/derived/outcomes_agent/2025-01-31.csv | identical |
| 2025-02-28 | data/derived/outcomes/2025-02-28.csv | data/derived/outcomes_agent/2025-02-28.csv | identical |
| 2025-03-31 | data/derived/outcomes/2025-03-31.csv | data/derived/outcomes_agent/2025-03-31.csv | identical |
| 2026-06-30 | data/derived/outcomes/2026-06-30.csv | data/derived/outcomes_agent/2026-06-30.csv | identical |
| 2026-07-31 | data/derived/outcomes/2026-07-31.csv | data/derived/outcomes_agent/2026-07-31.csv | identical |
| 2026-08-31 | data/derived/outcomes/2026-08-31.csv | data/derived/outcomes_agent/2026-08-31.csv | identical |
| 2026-09-30 | data/derived/outcomes/2026-09-30.csv | data/derived/outcomes_agent/2026-09-30.csv | identical |
| 2026-11-20 | data/derived/outcomes/2026-11-20.csv | data/derived/outcomes_agent/2026-11-20.csv | identical |
| 2026-11-20_live-named | data/derived/outcomes/2026-11-20_live-named.csv | data/derived/outcomes_agent/2026-11-20_live-named.csv | identical |
| 2026-11-27 | data/derived/outcomes/2026-11-27.csv | data/derived/outcomes_agent/2026-11-27.csv | identical |
| 2026-11-27_live-named | data/derived/outcomes/2026-11-27_live-named.csv | data/derived/outcomes_agent/2026-11-27_live-named.csv | identical |

## Verification workbook (cell by cell)

results/verification_with_live2.xlsx vs results/agent/verification_with_live2.xlsx, both made by src/12_verification_workbook.py (the re-run read data/derived/outcomes_agent/ via OUTCOMES_DIR).

| sheet | cells compared | differing cells |
|---|---|---|
| inputs | 23072 | 0 |
| calc | 13250 | 0 |
| python_output | 4770 | 0 |
| diff | 7950 | 0 |
| notes | 125 | 0 |

Limit: openpyxl compares stored values and formula text; it does not calculate the formulas. No spreadsheet engine (LibreOffice) is installed here, so the `diff` sheet's |diff| < 1e-8 flags were not evaluated in this run. Because every cell, including every formula, is identical to the original workbook, any hand-check result on the original applies unchanged to this copy. I am not sure whether the original's formulas were opened and checked in Excel; that is outside this run.

## Differences

None. Every re-scored table, every outcome file and every workbook cell is identical to the committed original.
