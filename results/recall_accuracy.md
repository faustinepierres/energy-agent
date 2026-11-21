# Recall check

Made by `src/07_recall_score.py`. Truth = top or bottom half of the 41 stocks by return from the entry open to the exit close (adjusted); the median stock is left out, so 20 are top and 20 bottom.

**Unit of analysis: rounds.** The 40 answers in a round are not independent (stocks in the same group move together, and one rule can decide most answers at once), so each round is one observation. There are only 4 rounds before the cutoff and 3 after (2026-08-31 excluded as invalid): too few for a reliable test. Every 2026 answer was confidence 1, so the confidence-3 column exists only for 2025.

## Per round

| round | period | holding | accuracy | confidence 3 only | answered top |
|---|---|---|---|---|---|
| 2024-12-31 | 2025 (before cutoff) | 2025-01-02 → 2025-01-31 | 34/40 = 85.0% | 3/3 = 100.0% | 20/40 |
| 2025-01-31 | 2025 (before cutoff) | 2025-02-03 → 2025-02-28 | 32/40 = 80.0% | 9/9 = 100.0% | 20/40 |
| 2025-02-28 | 2025 (before cutoff) | 2025-03-03 → 2025-03-31 | 37/40 = 92.5% | 5/5 = 100.0% | 19/40 |
| 2025-03-31 | 2025 (before cutoff) | 2025-04-01 → 2025-04-30 | 33/40 = 82.5% | 11/11 = 100.0% | 19/40 |
| 2026-06-30 | 2026 (after cutoff, control) | 2026-07-01 → 2026-07-31 | 9/40 = 22.5% | n/a | 19/40 |
| 2026-07-31 | 2026 (after cutoff, control) | 2026-08-03 → 2026-08-31 | 15/40 = 37.5% | n/a | 19/40 |
| 2026-09-30 | 2026 (after cutoff, control) | 2026-10-01 → 2026-10-30 | 3/40 = 7.5% | n/a | 19/40 |

## Per period (mean of per-round accuracies)

| period | rounds | mean accuracy | lowest | highest |
|---|---|---|---|---|
| 2025 (before cutoff) | 4 | 85.0% | 80.0% | 92.5% |
| 2026 (after cutoff, control) | 3 | 22.5% | 7.5% | 37.5% |

## Appendix: answer-level binomial tests (overstated: answers are not independent)

Two-sided binomial test against 50%, treating every answer as independent. Because answers move together, these p-values are too small; they are kept only for the record.

| scope | accuracy | p | confidence 3 only | p |
|---|---|---|---|---|
| 2024-12-31 | 34/40 = 85.0% | 0.000 | 3/3 = 100.0% | 0.250 |
| 2025-01-31 | 32/40 = 80.0% | 0.000 | 9/9 = 100.0% | 0.004 |
| 2025-02-28 | 37/40 = 92.5% | 0.000 | 5/5 = 100.0% | 0.062 |
| 2025-03-31 | 33/40 = 82.5% | 0.000 | 11/11 = 100.0% | 0.001 |
| 2026-06-30 | 9/40 = 22.5% | 0.001 | n/a | n/a |
| 2026-07-31 | 15/40 = 37.5% | 0.154 | n/a | n/a |
| 2026-09-30 | 3/40 = 7.5% | 0.000 | n/a | n/a |
| 2025 (before cutoff), all answers pooled | 136/160 = 85.0% | 0.000 | 28/28 = 100.0% | 0.000 |
| 2026 (after cutoff, control), all answers pooled | 27/120 = 22.5% | 0.000 | n/a | n/a |

## Appendix: excluded round 2026-08-31 (invalid reply: prose before the JSON block (plan.md, 'Excluded round'))

Excluded from every headline number and per-period mean above. Why: the reply had prose before its JSON block, which the validator (committed before any recall call) rejects; the user decided to exclude it before any recall score had been computed (plan.md, 'Excluded round'). Reported here so the exclusion can be checked. Answers read from the JSON block inside the reply.

| round | period | holding | accuracy | confidence 3 only | answered top |
|---|---|---|---|---|---|
| 2026-08-31 (excluded) | 2026 (after cutoff, control) | 2026-09-01 → 2026-09-30 | 22/40 = 55.0% | n/a (all confidence [1]) | 20/40 |

With this round included, the 2026 mean of per-round accuracies would be 30.6% over 4 rounds, instead of 22.5% without it. Excluding it therefore lowers the 2026 mean and widens the gap between the two periods, in the direction that favours the memory reading.
