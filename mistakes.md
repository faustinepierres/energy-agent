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
