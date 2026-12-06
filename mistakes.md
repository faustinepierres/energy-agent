# mistakes.md

## 2026-11-21 — Commodity lag chosen without a stated source, and some of its effects left unstated

**What went wrong.** In `src/03_snapshots.py` I lag the oil and gas columns by 5 trading days, because FRED publishes
DCOILWTICO and DHHNGSP a few days late. The lag was in the draft approved for plan.md, but I picked the number 5 myself
without a source for FRED's actual delay ("a cautious guess"). Several of its effects were not written anywhere:
- the 21-day commodity change runs from t−26 to t−5 trading days, while the stock columns run up to t, so the
  windows are not aligned;
- "trading days" means the SPY calendar;
- in the live round the table uses 2026-11-13 although a value for 2026-11-17 was already available;
- the historical rounds use today's FRED file, whose values may have been revised since they were first published.
  I am not sure whether these two series are revised.

**How it was found.** The user reviewed the snapshot step before the live round and asked why the lag exists and
whether it is applied the same in every round. A check of all nine rounds showed it is: the commodity date is
always exactly 5 SPY trading days before t, and a value exists on that date in every round.

**Rule added to AGENTS.md (Leak prevention).** Every data-timing rule (lag, window, calendar) is written in plan.md
with its reason and its effect on each round before a script uses it, and an invented number is labelled as such.

## 2026-11-21 — Added-context check compared each session's own id

**What went wrong.** `05_check_messages.py` requires the context Claude Code adds to be identical for all three
sub-agents. In the real anonymised live round (2026-11-20) it failed. The only difference was the scratchpad path
in the environment section, which contains each `claude -p` session's own random session id. My dry runs used a fake
`claude` without that path, and the Run 3 tools test compared only kinds of context, not full text, so the check had
never seen real `claude -p` context side by side.

**How it was found.** The check failed on the first real round; a line-by-line diff of the three saved
`added_context.json` files showed the session id as the only difference.

**Fix.** Before comparing, each sub-agent's own session id is replaced by `<SESSION>`; nothing else is normalised,
and the check reports when the raw texts differ only by that id. The saved files were not changed.

**Rule added to AGENTS.md (Working habits).** Before the first real run of a check, test it on real tool output, not
only on fakes; when a check is changed after it has run on real data, log the change here and keep the original
saved files.

## 2026-11-21 — Recall truth computed from real prices during a dry run

**What went wrong.** To test `src/07_recall_score.py` I ran it on fake recall answers, but against the real
`data/raw/prices.csv`. It therefore computed the real top/bottom split for two rounds (2024-12-31 and 2026-06-30)
before any real recall reply existed. Output seen: the left-out median stock of each round (AMT, IRM) and the
accuracy of random fake answers; the top/bottom list itself was not printed. No model saw any of it, and the recall
messages are fixed by plan.md, so the recall calls cannot be affected; but it breaks the order "truth only after the
replies are committed" in spirit.

**How it was found.** I noticed it reading the dry-run output, before committing, and reported it to the user.

**Rule added to AGENTS.md (Leak prevention).** Dry runs of any outcome or truth script use fake prices, never the
real outcome data for a round whose replies are not yet committed.

## 2026-11-21 — Recall baseline of 50% assumed independent answers

**What went wrong.** plan.md's recall check (written by me, approved by the user) said that pure guessing gives 50%
and tested each period's accuracy against 50% with a binomial test over all answers (160 for 2025, 120 for 2026).
Both rest on the 40 answers in a round being independent. They are not: stocks in the same group move together, and
a model that follows one rule (for example "volatile AI-power and nuclear names beat utilities and oil") gets most
answers right or most wrong at once. The 2026 control showed it: 22.5% overall and 3/40 = 7.5% in October 2026,
far from 50%. The answer-level p-values in results/recall_accuracy.md are therefore overstated, and the real number
of independent observations is closer to the number of rounds (4 before the cutoff, 3 after).

**How it was found.** The 2026 control rounds came out far below 50%. The model's own explanation in the excluded
2026-08-31 reply described a single group/volatility rule; the user then asked for the rounds to be treated as the
unit and for the assumption to be logged.

**Rule added to AGENTS.md (Working habits).** Before using a chance baseline or a test, state what it assumes is
independent. When answers can move together (same group, same rule, same round), use the round as the unit, and
label any answer-level p-value as overstated.

## 2026-12-06 — Stock list used for every rating round without the planned market-cap check

**What went wrong.** plan.md's stock-list rule is "largest US-listed companies by market cap in each group, trading
on or before 2024-07-01". The 41 tickers were a candidate list that Claude wrote from memory on 2026-11-20. The planned
check of each group's ranking against a market-cap source (companiesmarketcap.com) was never done, and plan.md kept
the placeholder "Market-cap source and date: TO BE FILLED IN BY ME" from the setup commit (66de46a) through every
rating round (historical, Live 1, Live 2) and every score. Only the listing-date condition was checked:
`src/01_download.py` flags a ticker as LATE_START if its prices begin after 2024-07-01. Effects:
- the universe may not match the rule, so every benchmark ($\bar r_U$) and score applies to this list only;
- a list written from memory in November 2026 may lean toward names that became large or well known by mid-2026,
  which overlaps the 2025 rounds. I am not sure whether or how much this affects the before/after comparison;
- the ratings cannot be redone on a corrected list without new calls, so the saved files stay as they are.

**How it was found.** The analysis report (analysis_report.md, 2026-12-05) listed the market-cap field as still open.
The user then recorded in plan.md (7b17cdb) that there is no source and that the list was never verified.

**Rule added to AGENTS.md (Working habits).** Every input check that plan.md describes (stock list, data sources) is
done, and its result written in plan.md, before the first rating call. No placeholder ("TO BE FILLED IN") may remain
in plan.md when a model call is made.
