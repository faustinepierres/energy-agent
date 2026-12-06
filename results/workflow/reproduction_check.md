# Reproduction check (workflow run)

Made by `src/19_reproduction_check.py`. The workflow re-ran `07_recall_score.py`, `08_recall_rules.py`, `09_score_allocations.py` and `12_verification_workbook.py` from the committed replies and raw prices, writing to `results/workflow/` and `data/derived/outcomes_workflow/`. Each output is compared with the original.

## Tables

| file | original sha256 (first 12) | workflow sha256 (first 12) | identical |
|---|---|---|---|
| recall_accuracy.md | f26f06e1f1b7 | f26f06e1f1b7 | yes |
| recall_rules.md | 8b931c348128 | 8b931c348128 | yes |
| allocation_scores.md | 7f55549bbe78 | 7f55549bbe78 | yes |

## Outcome files (data/derived/outcomes vs data/derived/outcomes_workflow)

12 original files, 12 workflow files; file names only in one folder: none.

| file | identical |
|---|---|
| 2024-12-31.csv | yes |
| 2025-01-31.csv | yes |
| 2025-02-28.csv | yes |
| 2025-03-31.csv | yes |
| 2026-06-30.csv | yes |
| 2026-07-31.csv | yes |
| 2026-08-31.csv | yes |
| 2026-09-30.csv | yes |
| 2026-11-20.csv | yes |
| 2026-11-20_live-named.csv | yes |
| 2026-11-27.csv | yes |
| 2026-11-27_live-named.csv | yes |

## Verification workbook

results/verification_with_live2.xlsx vs results/workflow/verification.xlsx, compared cell by cell (stored value or formula) on every sheet.

- non-empty cells: 23946 original, 23946 workflow
- cells that differ: 0
- the workflow copy was recalculated outside Excel (formulas package): 609 of 609 checks passed (workflow step 4, not re-run here).

## Summary

16 of 16 compared items identical.
