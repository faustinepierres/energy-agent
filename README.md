# Energy agent: can AI investor personas pick energy stocks?

Business Analytics class project, Bocconi University, December 2026.

Three Claude Opus sub-agents (risk-averse, neutral, risk-lover) each split $100,000 across 41 US energy and
data-center stocks, using only an anonymised table of past returns and ratios. Their picks are scored against the
equal-weighted average of all 41 stocks over the following month. Because the model (`claude-opus-5-5`) has a
knowledge cutoff at the end of June 2026, rounds before the cutoff may reflect memory rather than prediction, so the
project compares rounds before and after the cutoff and runs a separate check of what the model remembers.

## Main results

- After the cutoff (4 monthly rounds, Jul to Oct 2026), only the risk-averse persona beat the list: +4.18% a month,
  permutation p = 0.006 (0.054 after a Bonferroni correction for nine tests). The other two show no detectable skill.
- Before the cutoff (4 rounds, Jan to Apr 2025), all three were positive but none significantly.
- Given real tickers and dates, the model placed stocks in the correct half 85.0% of the time for 2025 and 22.5% for
  2026: it remembers 2025 outcomes.
- With 4 rounds per period, these are few observations, and none of the results support a causal claim.

Every number comes from a file in `results/`, made by a numbered script in `src/`.

## Folder structure

| Path | Contents |
| --- | --- |
| `plan.md` | Research question, refutation criteria, rounds, scoring and test, all written before any scoring |
| `agents.md` | Working rules, including the leak-prevention rules |
| `mistakes.md` | Mistakes caught during the project, how they were found, and the rule each one added |
| `.claude/agents/` | The four persona files (risk-averse, neutral, risk-lover, recall) |
| `src/` | Numbered scripts, run in number order; shared code in `src/energy_agent/` |
| `data/raw/` | Downloaded prices (Yahoo Finance, adjusted) and FRED oil and gas series; never modified |
| `data/derived/snapshots/` | The table built for each decision date |
| `data/derived/ratings/` | Every message, reply and added context, saved write-once before outcomes were computed |
| `data/derived/outcomes/` | Realised returns for each round |
| `results/` | Scores, recall check, rule check, tools test and a verification workbook |

## How to reproduce the results

Requires Python 3.14 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python src/07_recall_score.py         # results/recall_accuracy.md
uv run python src/08_recall_rules.py         # results/recall_rules.md
uv run python src/09_score_allocations.py    # results/allocation_scores.md
uv run python src/12_verification_workbook.py  # results/verification.xlsx
```

These scripts take no arguments and read only saved files. The other scripts are listed for completeness and are
not needed to check the results:

- `01_download.py`, `10_download_live.py`, `11_download_history_live2.py` download data; they never overwrite
  existing files.
- `03_snapshots.py` builds the snapshot tables.
- `04_log_ratings.py` and `06_recall.py` call the sub-agents through the Claude Code CLI in a separate clean folder
  (`~/energy-ratings/`) with all tools off; re-running them would make new model calls.
- `02_tools_test_report.py` and `05_check_messages.py` check what the sub-agents could see and use.

## Order of events

Git history shows each round's replies committed before its outcomes were scored: for example, the historical
allocation replies in `09f54f0` before the scores in `db9269f`, and the recall replies in `40c500e` before the
recall results in `54ead5c`.
