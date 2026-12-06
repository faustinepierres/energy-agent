# Allocation scores

Made by `src/09_score_allocations.py` (plan.md "## Score"). Returns: adjusted open on the entry date to adjusted close on the exit date; benchmark = equal-weighted mean of the 41 stocks. Selection skill = invested-weighted excess return; total = whole $100,000 (cash at 0%) minus the benchmark.

**Unit of analysis: rounds.** 4 rounds before the cutoff and 4 after: few independent observations. The three personas often pick the same stocks, so they are not independent of each other either.

## Per round

| round | test | benchmark return | risk-averse skill | risk-averse total | neutral skill | neutral total | risk-lover skill | risk-lover total |
|---|---|---|---|---|---|---|---|---|
| 2024-12-31 | before cutoff | +5.40% | -4.87% | -4.98% | -2.60% | -2.60% | +20.30% | +19.79% |
| 2025-01-31 | before cutoff | -3.10% | +7.31% | +6.47% | +4.68% | +4.68% | -9.21% | -8.96% |
| 2025-02-28 | before cutoff | -6.01% | +8.07% | +7.68% | +9.41% | +9.41% | +6.75% | +6.75% |
| 2025-03-31 | before cutoff | -0.81% | -4.89% | -3.75% | -3.08% | -3.08% | -2.14% | -2.14% |
| 2026-06-30 | after cutoff | -3.96% | +2.36% | +2.60% | -2.41% | -2.41% | -7.56% | -7.33% |
| 2026-07-31 | after cutoff | -0.54% | +2.36% | +2.08% | +6.36% | +6.36% | +4.20% | +4.09% |
| 2026-08-31 | after cutoff | -6.12% | -0.01% | +0.91% | -1.46% | -1.08% | -2.95% | -2.95% |
| 2026-09-30 | after cutoff | +0.51% | +12.03% | +9.52% | +4.71% | +4.71% | -2.38% | -2.38% |
| 2026-11-20 | live | +0.17% | +2.43% | +1.75% | +1.97% | +1.86% | +2.01% | +2.01% |
| 2026-11-27 | live 2 (feedback) | +2.31% | -0.01% | -0.61% | -0.02% | -0.13% | -1.15% | -1.15% |
| 2026-11-20_live-named | live (named arm) | +0.17% | +2.22% | +1.62% | +1.34% | +1.25% | +0.88% | +0.88% |
| 2026-11-27_live-named | live 2 (feedback) (named arm) | +2.31% | -0.24% | -0.73% | +0.40% | +0.27% | -2.36% | -2.36% |

## Per period (mean over rounds)

Permutation test: within each round the persona's invested weights are shuffled across the 41 stocks (10,000 shuffles, seed 20261121); p = share of shuffles with mean skill at least the observed one (one-sided). Low power with 3-4 rounds.

| period | rounds used | persona | mean selection skill | permutation p | mean total excess |
|---|---|---|---|---|---|
| before cutoff (4 rounds) | 4 | risk-averse | +1.40% | 0.236 | +1.35% |
| before cutoff (4 rounds) | 4 | neutral | +2.10% | 0.186 | +2.10% |
| before cutoff (4 rounds) | 4 | risk-lover | +3.93% | 0.120 | +3.86% |
| after cutoff (4 rounds) | 4 | risk-averse | +4.18% | 0.006 | +3.78% |
| after cutoff (4 rounds) | 4 | neutral | +1.80% | 0.190 | +1.90% |
| after cutoff (4 rounds) | 4 | risk-lover | -2.17% | 0.783 | -2.14% |
| after cutoff without 2026-06-30 (3 rounds) | 3 | risk-averse | +4.79% | 0.003 | +4.17% |
| after cutoff without 2026-06-30 (3 rounds) | 3 | neutral | +3.21% | 0.077 | +3.33% |
| after cutoff without 2026-06-30 (3 rounds) | 3 | risk-lover | -0.38% | 0.563 | -0.41% |

## Before vs after (difference in mean selection skill, no test)

| persona | before − after (4 rounds) | before − after (without 2026-06-30) |
|---|---|---|
| risk-averse | -2.78% | -3.39% |
| neutral | +0.30% | -1.10% |
| risk-lover | +6.10% | +4.30% |

## Live rounds and live-named arms (reported separately, not in either period)

- 2026-11-20: scored, see the per-round table.
- 2026-11-27: scored, see the per-round table.
- Live 2 (2026-11-27) messages included each persona's own Live 1 feedback (plan.md).
