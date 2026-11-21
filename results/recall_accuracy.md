# Recall check

Made by `src/07_recall_score.py`. Truth = top or bottom half of the 41 stocks by return from the entry open to the exit close (adjusted); the median stock is left out, so 20 are top and 20 bottom. Two-sided binomial test against 50%. The 40 answers in a round are not independent (stocks in the same group move together), so the p-values are likely too small; I am not sure by how much.

## Per round

| round | period | holding | accuracy | confidence 3 only | answered top |
|---|---|---|---|---|---|
| 2024-12-31 | 2025 (before cutoff) | 2025-01-02 → 2025-01-31 | 34/40 = 85.0% (p = 0.000) | 3/3 = 100.0% (p = 0.250) | 20/40 |
| 2025-01-31 | 2025 (before cutoff) | 2025-02-03 → 2025-02-28 | 32/40 = 80.0% (p = 0.000) | 9/9 = 100.0% (p = 0.004) | 20/40 |
| 2025-02-28 | 2025 (before cutoff) | 2025-03-03 → 2025-03-31 | 37/40 = 92.5% (p = 0.000) | 5/5 = 100.0% (p = 0.062) | 19/40 |
| 2025-03-31 | 2025 (before cutoff) | 2025-04-01 → 2025-04-30 | 33/40 = 82.5% (p = 0.000) | 11/11 = 100.0% (p = 0.001) | 19/40 |
| 2026-06-30 | 2026 (after cutoff, control) | 2026-07-01 → 2026-07-31 | 9/40 = 22.5% (p = 0.001) | n/a | 19/40 |
| 2026-07-31 | 2026 (after cutoff, control) | 2026-08-03 → 2026-08-31 | 15/40 = 37.5% (p = 0.154) | n/a | 19/40 |
| 2026-09-30 | 2026 (after cutoff, control) | 2026-10-01 → 2026-10-30 | 3/40 = 7.5% (p = 0.000) | n/a | 19/40 |

## Per period

| period | rounds | accuracy | confidence 3 only |
|---|---|---|---|
| 2025 (before cutoff) | 4 | 136/160 = 85.0% (p = 0.000) | 28/28 = 100.0% (p = 0.000) |
| 2026 (after cutoff, control) | 3 | 27/120 = 22.5% (p = 0.000) | n/a |
