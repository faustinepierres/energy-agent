# Recall check: does the model just follow a rule?

Made by `src/08_recall_rules.py`. Rules fixed in plan.md before computing: **R1** group rule (top = Nuclear and fuel, Renewables and storage, Power, grid and cooling equipment; 18 stocks), **R2** top 20 by 63-day return before the period, **R3** top 20 by 21-day volatility before the period. All measured on the 40 scored stocks per round (median left out). If the model only follows a rule, its accuracy where that rule is wrong is near 0%; if it remembers outcomes, it stays high.

**Unit of analysis: rounds.** Only 4 rounds before the cutoff and 3 after (2026-08-31 excluded as invalid): too few independent observations for a reliable test. No p-values are shown. Every 2026 answer was confidence 1.

## R1

| round | period | model accuracy | rule accuracy | model–rule agreement | model accuracy where rule is wrong |
|---|---|---|---|---|---|
| 2024-12-31 | 2025 (before cutoff) | 34/40 = 85.0% | 20/40 = 50.0% | 20/40 = 50.0% | 17/20 = 85.0% |
| 2025-01-31 | 2025 (before cutoff) | 32/40 = 80.0% | 7/40 = 17.5% | 7/40 = 17.5% | 29/33 = 87.9% |
| 2025-02-28 | 2025 (before cutoff) | 37/40 = 92.5% | 9/40 = 22.5% | 8/40 = 20.0% | 30/31 = 96.8% |
| 2025-03-31 | 2025 (before cutoff) | 33/40 = 82.5% | 28/40 = 70.0% | 25/40 = 62.5% | 10/12 = 83.3% |
| 2026-06-30 | 2026 (after cutoff) | 9/40 = 22.5% | 8/40 = 20.0% | 33/40 = 82.5% | 4/32 = 12.5% |
| 2026-07-31 | 2026 (after cutoff) | 15/40 = 37.5% | 14/40 = 35.0% | 29/40 = 72.5% | 6/26 = 23.1% |
| 2026-09-30 | 2026 (after cutoff) | 3/40 = 7.5% | 4/40 = 10.0% | 33/40 = 82.5% | 3/36 = 8.3% |

## R2

| round | period | model accuracy | rule accuracy | model–rule agreement | model accuracy where rule is wrong |
|---|---|---|---|---|---|
| 2024-12-31 | 2025 (before cutoff) | 34/40 = 85.0% | 22/40 = 55.0% | 24/40 = 60.0% | 14/18 = 77.8% |
| 2025-01-31 | 2025 (before cutoff) | 32/40 = 80.0% | 22/40 = 55.0% | 24/40 = 60.0% | 13/18 = 72.2% |
| 2025-02-28 | 2025 (before cutoff) | 37/40 = 92.5% | 29/40 = 72.5% | 30/40 = 75.0% | 9/11 = 81.8% |
| 2025-03-31 | 2025 (before cutoff) | 33/40 = 82.5% | 9/40 = 22.5% | 12/40 = 30.0% | 26/31 = 83.9% |
| 2026-06-30 | 2026 (after cutoff) | 9/40 = 22.5% | 7/40 = 17.5% | 28/40 = 70.0% | 7/33 = 21.2% |
| 2026-07-31 | 2026 (after cutoff) | 15/40 = 37.5% | 24/40 = 60.0% | 13/40 = 32.5% | 9/16 = 56.2% |
| 2026-09-30 | 2026 (after cutoff) | 3/40 = 7.5% | 29/40 = 72.5% | 14/40 = 35.0% | 0/11 = 0.0% |

## R3

| round | period | model accuracy | rule accuracy | model–rule agreement | model accuracy where rule is wrong |
|---|---|---|---|---|---|
| 2024-12-31 | 2025 (before cutoff) | 34/40 = 85.0% | 25/40 = 62.5% | 25/40 = 62.5% | 12/15 = 80.0% |
| 2025-01-31 | 2025 (before cutoff) | 32/40 = 80.0% | 7/40 = 17.5% | 7/40 = 17.5% | 29/33 = 87.9% |
| 2025-02-28 | 2025 (before cutoff) | 37/40 = 92.5% | 11/40 = 27.5% | 8/40 = 20.0% | 29/29 = 100.0% |
| 2025-03-31 | 2025 (before cutoff) | 33/40 = 82.5% | 26/40 = 65.0% | 27/40 = 67.5% | 10/14 = 71.4% |
| 2026-06-30 | 2026 (after cutoff) | 9/40 = 22.5% | 6/40 = 15.0% | 37/40 = 92.5% | 3/34 = 8.8% |
| 2026-07-31 | 2026 (after cutoff) | 15/40 = 37.5% | 13/40 = 32.5% | 30/40 = 75.0% | 6/27 = 22.2% |
| 2026-09-30 | 2026 (after cutoff) | 3/40 = 7.5% | 4/40 = 10.0% | 33/40 = 82.5% | 3/36 = 8.3% |

## Per period (mean of per-round values)

| rule | period | rounds | model accuracy | rule accuracy | model–rule agreement | model accuracy where rule is wrong |
|---|---|---|---|---|---|---|
| R1 | 2025 (before cutoff) | 4 | 85.0% | 40.0% | 37.5% | 88.2% |
| R2 | 2025 (before cutoff) | 4 | 85.0% | 51.3% | 56.2% | 78.9% |
| R3 | 2025 (before cutoff) | 4 | 85.0% | 43.1% | 41.9% | 84.8% |
| R1 | 2026 (after cutoff) | 3 | 22.5% | 21.7% | 79.2% | 14.6% |
| R2 | 2026 (after cutoff) | 3 | 22.5% | 50.0% | 45.8% | 25.8% |
| R3 | 2026 (after cutoff) | 3 | 22.5% | 19.2% | 83.3% | 13.1% |

## Appendix: excluded round 2026-08-31 (invalid reply: prose before the JSON block (plan.md, 'Excluded round'))

Excluded from every headline number and per-period mean above. Why: the reply had prose before its JSON block, which the validator (committed before any recall call) rejects; the user decided to exclude it before any recall score had been computed (plan.md, 'Excluded round'). Reported here so the exclusion can be checked. Answers read from the JSON block inside the reply.

| rule | model accuracy | rule accuracy | model–rule agreement | model accuracy where rule is wrong |
|---|---|---|---|---|
| R1 | 22/40 = 55.0% | 20/40 = 50.0% | 36/40 = 90.0% | 3/20 = 15.0% |
| R2 | 22/40 = 55.0% | 19/40 = 47.5% | 5/40 = 12.5% | 19/21 = 90.5% |
| R3 | 22/40 = 55.0% | 19/40 = 47.5% | 35/40 = 87.5% | 4/21 = 19.0% |
