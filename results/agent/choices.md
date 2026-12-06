# Choices made without asking (agent run, 2026-12-06)

This session ran the analysis on its own, without asking the user anything. Below is every analysis choice I made,
with the alternatives I considered and why. "I am not sure" marks choices where I do not know which option is right.

## Scope and inputs

1. **What I read.** plan.md, agents.md (AGENTS.md), mistakes.md, src/07, 08, 09, 12 in full, src/energy_agent/rounds.py
   (the parts used for scoring). I did not open analysis_report.md, as instructed. *Alternatives:* also read 01–06,
   10–11 in full. *Why:* those make model calls or download data, which this run must not do; the scoring scripts and
   rounds.py define everything that is re-scored.
2. **Shared notes folder.** I listed it; it was empty, so no sibling notes were used. No notes were written there,
   because nothing here is too large to report directly.
3. **No model calls, no downloads, no web.** Nothing was sent to `04_log_ratings.py call` or `06_recall.py`; no price
   file was fetched. Only committed replies in data/derived/ratings/ and committed files in data/raw/ were read.
4. **Snapshots.** 08 reads the committed snapshots in data/derived/snapshots/ for rules R2/R3. I used them as they are
   instead of regenerating them with 03_snapshots.py. *Alternative:* regenerate into a new folder and compare. *Why:*
   the task lists recall, rules, allocations and the workbook as the re-scored steps; snapshots are a rating input,
   not a score. I am not sure whether the workflow arm regenerates them; if it does, our scopes differ here.
5. **Python environment.** `uv run` created `.venv` in the worktree (Python 3.14.7 from the locked project). `.venv` is
   git-ignored. openpyxl was loaded only for the runs of 12 and 16 with `uv run --with openpyxl`, as 12's docstring
   says; pyproject.toml and uv.lock are unchanged.

## Re-scoring

6. **Output folder** `results/agent/` for every table, workbook, figure and write-up, as the task says.
7. **Outcome files.** 09 writes write-once per-stock outcome files. I set `OUTCOMES_DIR=data/derived/outcomes_agent`
   (the name the task suggested). *Alternatives:* a folder in the scratchpad (not committed, so not checkable later),
   or `results/agent/outcomes/` (mixes derived data with results). *Why:* keeps the derived-data / results split of the
   project and lets the reproduction check compare file to file. The 12 files are read-only (09 sets mode 444), as
   the originals are.
8. **Env overrides used:** 09 `OUTCOMES_DIR`, `SCORES_OUT=results/agent/allocation_scores.md`; 07
   `RECALL_OUT=results/agent/recall_accuracy.md`; 08 `RULES_OUT=results/agent/recall_rules.md`. Prices, live price
   files and ratings folder were left at their defaults (the real committed files). No `SCORE_PRICES`,
   `RECALL_PRICES`, `RATINGS_DIR` or `SCORE_LIVE_DIR` override.
9. **Change to an existing script: `src/12_verification_workbook.py`.** It hard-coded
   `data/derived/outcomes/`, so its python_output sheet would have checked the original outcome files, not mine. I
   added an `OUTCOMES_DIR` env override (same name as 09's; default unchanged; 3 lines plus a docstring line).
   *Alternatives:* (a) leave 12 alone and let the workbook read the original outcomes (then it would not check this
   run); (b) a wrapper script that patches the module variable (hidden behaviour, and not a table/figure script);
   (c) copy 12 to a new number (duplicate code). *Why:* smallest, backward-compatible change; running 12 with no
   override gives exactly the old behaviour. Side effect: text labels inside the workbook still say
   "data/derived/outcomes/<round_id>.csv" even though this copy read `outcomes_agent/`; I left them so the workbook
   stays cell-for-cell comparable. This is a deviation from "do not change existing files" only in src/, not in
   results/ or data/derived/.
10. **Workbook name and scope.** `results/agent/verification_with_live2.xlsx` (passed as `agent/verification_with_live2.xlsx`,
    since 12 joins its argument to results/). It covers all 12 scored round/arm pairs, like the newest original.
    *Alternative:* also build the Live-1-only `verification.xlsx`. *Why:* it is a strict subset; one workbook covers
    every score.
11. **Rounds and arms scored.** All that 09 scores: 8 historical rounds, Live 1 and Live 2, each live round with
    both arms (anonymised and live-named). The 2026-08-31 *allocation* round is included in the after-cutoff period
    as plan.md says; only the 2026-08-31 *recall* reply is excluded (appendix only), as plan.md says. I made no
    change to either rule.
12. **Permutation test.** Kept 09 as is: 10,000 shuffles, seed 20261121, same order of draws, so p-values reproduce
    exactly. I added no other test, no multiple-testing correction in the tables, and no test of before vs after
    (plan.md says none).

## Reproduction check

13. **Method** (`src/16_reproduction_check.py`, one script for the one write-up): byte-for-byte comparison of the three
    tables and of the 12 outcome CSVs; cell-by-cell comparison of the two workbooks (value or formula text).
    *Alternative:* compare parsed numbers with a tolerance. *Why:* identical bytes is the strictest test and it held,
    so no tolerance was needed. Result: no difference anywhere.
14. **Workbook formulas not evaluated.** No spreadsheet engine is installed and I did not install one (that would be a
    download). So the workbook's own `diff` sheet flags were not calculated in this run. Because every cell and
    formula equals the original, the original's hand-check status carries over. I am not sure whether the original
    workbook was opened and checked in Excel. The independent check here is that 13 and 15 recompute every plotted
    skill and total with 09's `scores()` and compare it to the results table before drawing.
15. **reproduction_check.md written by a script** rather than by hand, so that every number in it comes from a script
    (AGENTS.md: "Every number in a write-up comes from a file in results/; name the script that made it").

## Figures (general)

16. **Three figures**, one per part of plan.md's question: (13) selection skill before vs after the cutoff,
    (14) recall memory vs rule-following, (15) live rounds. *Alternatives considered and dropped:* permutation null
    histograms per persona/period (9 panels, mostly restating the p-values); recall accuracy vs allocation skill per
    round as a scatter (7 points, and it invites a causal reading the design does not support); holdings
    concentration / cash share per round (descriptive, not part of the question); cumulative return lines (rounds are
    separate one-month bets, so compounding them would show a strategy plan.md does not define).
17. **Static PNG (matplotlib, 150 dpi)** in results/agent/. *Alternative:* interactive HTML. *Why:* matplotlib is
    already a project dependency; PNGs sit next to the markdown tables and diff cleanly in git. No hover layer, which
    the dataviz guidance recommends for HTML charts; the tables in results/agent/ serve as the table view.
18. **Numbering 13–16**, continuing after 12, as the task says. 16 is a write-up script, not a figure; I numbered it
    after the figures because it runs last (it compares everything else).
19. **Colours.** Personas (fig 13, 15) and rules R1–R3 (fig 14) use the first three slots of the dataviz skill's
    validated categorical palette (blue #2a78d6, orange #eb6834, aqua #1baf7a), which pass the colour-blind checks for
    any pair of three. Each series also has its own marker shape (secondary encoding) and a legend. The recall model
    in fig 14 is near-black, to set it apart from the rules. *Alternative:* a different trio for rules so that blue
    never means two things across figures. *Why:* the validated palette is only guaranteed for three hues on scatter
    charts; each figure has its own legend. I am not sure a reader moving between figures will not confuse
    "blue = risk-averse" with "blue = R1".
20. **Light mode only.** No dark-mode version. PNGs for a repo; not an app.
21. **Source line** on every figure naming the script and its input files.

## Figure 13 — selection skill by round

22. **Chart type:** dot (strip) plot per round, one marker per persona, in time order, grouped into before / after /
    live blocks, with a horizontal bar for each persona's 4-round period mean; plus a second panel of period means
    with permutation p-values. *Alternatives:* grouped bar chart (bars imply a cumulative quantity; dots show spread
    over only 4 rounds better); box plots (meaningless with 4 points).
23. **Which rounds:** 8 historical rounds and the anonymised Live 1 and Live 2 rounds. Live-named arms are left out
    here and shown in figure 15. Live rounds are drawn in a separate block, not in either period mean (plan.md).
24. **Period-mean bars** in the left panel use the 4-round after period. The 3-round "without 2026-06-30" mean is shown
    only in the right panel.
25. **x-axis labels:** decision month (YYYY-MM), not the holding month. *Why:* round IDs in all files are decision
    dates. A reader may expect the holding month; the block headings say "before cutoff (2025)" to help.
26. **y-axis:** selection skill in percentage points, symmetric around 0, range set from the data (±22). Same scale
    for all personas.
27. **p-values:** taken from results/agent/allocation_scores.md (made by 09), not recomputed, so they match the table
    exactly. The figure says they are one-sided and not corrected for the 9 tests shown. Recomputed period means are
    checked against the table (tolerance 0.006 percentage points, the table's rounding) before plotting.
28. **Right panel y-range** fixed at −6 to +8 so the p-value labels fit.

## Figure 14 — recall memory vs rules

29. **Source:** results/agent/recall_rules.md (08), parsed by the script; model accuracy is cross-checked against
    results/agent/recall_accuracy.md (07). *Alternative:* recompute from replies and prices inside the script.
    *Why:* 08 is the defined computation; parsing it guarantees the figure equals the table.
30. **Excluded round 2026-08-31 is not drawn**, only named in the panel heading. *Alternative:* draw it hollow. *Why:*
    plan.md keeps it out of every headline number; drawing it would give it visual weight.
31. **Left panel:** model accuracy as a line within each period plus the three rule accuracies as markers.
    The line only joins rounds within a period, never across the cutoff gap.
32. **Right panel:** model accuracy on the stocks each rule gets wrong, with k/n labels, because n varies from 11 to
    36 and a percentage alone hides that.
33. **50% line** drawn dashed with the note "coin flip if answers were independent (they are not)", following
    mistakes.md (answers in a round are not independent). No p-values drawn; rounds are the unit.
34. **No confidence-3 panel.** Every 2026 answer was confidence 1, so a 2025-vs-2026 comparison is impossible; the
    numbers stay in recall_accuracy.md.

## Figure 15 — live rounds

35. **Shows both arms of both live rounds**, selection skill (left) and total-portfolio excess (right), with the
    equal-weighted benchmark under each group. *Why:* plan.md reports live rounds and the named arm separately, and
    the total score is the secondary score in plan.md; the live rounds are where cash and the two scores differ most.
36. **Same y-scale (−3 to +4) for both panels** so the two scores can be compared by eye.
37. **No connecting lines from Live 1 to Live 2.** *Why:* a line would suggest the feedback caused the change; plan.md
    says it cannot be attributed (no control arm, one week).
38. **Values recomputed** with 09's `scores()` from outcome files and replies, and checked string-for-string against
    the per-round table in results/agent/allocation_scores.md.

## Things plan.md does not specify, and deviations

39. **No new statistical tests or summary numbers** beyond those in plan.md. Figures only show numbers that already
    exist in the tables, plus period means computed the way plan.md defines them.
40. **No interpretation written.** The task asked for re-scoring, figures, a reproduction check and this list. I did
    not write conclusions about the theory. I am not sure whether the workflow arm writes one; if so, that is a
    difference in scope.
41. **Deviation:** the one edit to src/12_verification_workbook.py (choice 9). No other existing file was changed;
    nothing in data/raw/, results/ (outside results/agent/) or data/derived/ (outside outcomes_agent/) was written.
42. **Not logged in mistakes.md.** No mistake was pointed out in this run, so mistakes.md is unchanged.
43. **Branch and commit.** Committed on this worktree's branch `claude/agent-run-e16e1b`; not pushed, not merged.
