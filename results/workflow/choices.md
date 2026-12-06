# Choices made without asking (workflow run, 2026-12-06)

The workflow run was done step by step in the main session, and the user approved each step before it ran. Below is
every choice I (Claude) made **without asking**, including choices hidden inside options I offered. Choices the
user made are listed at the end for reference only. "I am not sure" marks choices where I do not know which option is
right.

## Setting up the two runs

1. **The options I offered framed the choices.** The four setup questions (scope, who runs the agent arm, output
   folder, which list) each had 2–3 options that I wrote, and one was marked "Recommended" each time. The user picked
   every recommended option. The options left out (for example, re-running snapshots or a different set of personas)
   were never offered.
2. **The agent session's brief was written by me**, and it steered that run in ways that make the two arms less
   independent:
   - it named three figure topics ("selection skill before vs after the cutoff, recall memory vs rule-following,
     live rounds"), and the agent made exactly one figure per topic;
   - it suggested the outcome folder name (`data/derived/outcomes_agent/`) and the script numbering (start at 13_);
   - it asked for `reproduction_check.md` and `choices.md` by name, and told it not to read `analysis_report.md`;
   - it started from this branch (`claude/analysis-report-results-scores-bb8ed3`), so the agent saw the same
     scripts, including the `12_` change from earlier today.
   I am not sure how different the agent's figures would have been with a brief that named no topics.
3. **Both arms ran at the same time**, not workflow first. The agent's worktree never contained any workflow output,
   so neither could see the other's results while running. The agent finished before workflow step 3.
4. **The 7-step plan and its order** (recall → rules → allocations → workbook → figures → reproduction check →
   choices) were mine. The user approved step 1 after seeing the plan, which I took as approval of the plan.

## Steps 1–3: re-scoring

5. **Output file names** in `results/workflow/` are the same as the originals, so files can be compared by name.
6. **No other env overrides.** Prices, live price files and the ratings folder were left at their committed
   defaults; only `RECALL_OUT`, `RULES_OUT`, `SCORES_OUT` and `OUTCOMES_DIR` were set. (`OUTCOMES_DIR` and the
   folder name were in the approved plan.)
7. **Byte-for-byte comparison** with `diff` after each step, rather than comparing parsed numbers with a tolerance.

## Step 4: verification workbook

8. **Output name** `results/workflow/verification.xlsx` (not `verification_with_live2.xlsx`), as in the plan. It still
   covers all 12 rounds and arms.
9. **Recalculated with the `formulas` Python package** (fetched by `uv` for that run only, into the scratchpad copy),
   because no spreadsheet engine is installed. The committed workbook is the uncalculated file, as the script
   writes it; the 609 of 609 result is from the scratchpad copy. I am not sure `formulas` evaluates every Excel
   function exactly as Excel does, but the Live 2 values it produced match `allocation_scores.md`.

## Step 5: figures (the user chose which two figures; everything below was mine)

10. **The four figure options I offered** (skill by round, recall vs rules, live arms, before vs after). Other forms
    were not offered (for example, permutation null histograms or holdings concentration).
11. **Figures read the results table, not the raw data.** Both scripts parse `results/workflow/allocation_scores.md`
    and plot those numbers as written (rounded to 0.01 percentage points). *Alternative:* recompute from outcome
    files with 09's `scores()`, as the agent did. *Why:* then every plotted number is the number in a results file.
    Cost: rounding to 2 decimals, and the scripts depend on the table's layout.
12. **Figure 17 leaves out the two live-named arms** (plan.md reports them separately). Only the anonymised Live 1
    and Live 2 rounds are drawn.
13. **Figure 17 is a grouped bar chart**, rounds in time order, x labels = decision month (YYYY-MM), plus "Live 1" /
    "Live 2". *Alternative:* dots per round. I am not sure bars are the better form: they make the single
    +20.30% round dominate the picture.
14. **Figure 17 bands:** before-cutoff and live blocks shaded, after-cutoff plain, with dashed dividers at the two
    boundaries (changed after the first render, where the before and after bands ran together).
15. **Figure 17 shows no period means**, which are left to figure 18.
16. **Figure 18 is a lollipop chart**, one stem per persona and period, with each value and its p-value written
    next to it, rounded to 0.1 percentage points.
17. **Bold for p < 0.05 in figure 18.** plan.md sets no significance threshold, so 0.05 is mine. No correction for
    the 9 tests is applied or mentioned on the figure, other than "low power".
18. **Colours:** the dataviz skill's default categorical slots 1–3 (blue, orange, aqua) for risk-averse, neutral,
    risk-lover in both figures. The skill's colour-blindness validator was not run (Node is not installed). Identity
    is also given by a legend in each figure. Text in ink greys, not series colours.
19. **Fixed y ranges** (−12% to +24% in figure 17, −4% to +6.5% in figure 18), chosen to fit the data and labels.
20. **Static PNG, light mode only, 150 dpi**, matplotlib (already a project dependency). No interactive or dark
    version.
21. **A source line on each figure** naming the input file and the script that made it.
22. **Script numbers 17 and 18**, skipping 13–16, which the agent run used on its branch.
23. **Write-once figures.** Both scripts refuse to overwrite an existing PNG. I deleted and re-rendered the first
    drafts (before anything was committed) to fix the layout.

## Step 6: reproduction check

24. **One script, `src/19_reproduction_check.py`**, writes the table, so every number in it comes from a script.
25. **Compared against `results/verification_with_live2.xlsx`**, not the older `verification.xlsx` (which lacks
    Live 2).
26. **The workbooks are compared cell by cell** (stored value or formula on every sheet), because the .xlsx bytes
    differ by save time. Recalculation is not re-run inside 19; it cites step 4's result.
27. **Hashes are the first 12 characters of SHA-256**, enough to tell files apart in a table.

## Step 7: this list and the comparison

28. **The agent's files were read from its branch with `git show`**, and its figures were copied to the scratchpad
    for viewing. Nothing from that branch was merged here.
29. **No interpretation of the results is written in this run**, the same as the agent run. The earlier
    `analysis_report.md` is unchanged.

## Decided by the user (for reference; not choices made without asking)

- Scope: re-score from committed inputs and add figures; no model calls.
- The agent arm runs as a fresh, separate session.
- Outputs go to `results/workflow/` and `results/agent/`.
- The list should cover choices made without asking.
- Run `12_verification_workbook.py` unchanged (no outcome-folder override).
- Make two figures: skill by round, and before vs after.
- Accept both figures as rendered.
