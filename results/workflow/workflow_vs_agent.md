# Workflow run vs agent run

Written by hand on 2026-12-06 from these files: workflow `results/workflow/reproduction_check.md`
(`src/19_reproduction_check.py`) and `results/workflow/choices.md`; agent `results/agent/reproduction_check.md`
(`src/16_reproduction_check.py`) and `results/agent/choices.md` on branch `claude/agent-run-e16e1b` (commit ccf0f64,
read with `git show`, not merged). No new numbers are computed here; counts are taken from those files.

## Same task, two ways

| | workflow | agent |
|---|---|---|
| who ran it | main session, the user approved each step | separate fresh session, told not to ask |
| times the user was asked | at setup (4 questions), then before every step (7 approvals), plus 2 decisions (how to run the workbook script, which figures) | 0 |
| inputs | committed replies and `data/raw/` prices; no model calls, no downloads | same |
| output folders | `results/workflow/`, `data/derived/outcomes_workflow/` | `results/agent/`, `data/derived/outcomes_agent/` |
| new scripts | `17_`, `18_` (figures), `19_` (reproduction check) | `13_`, `14_`, `15_` (figures), `16_` (reproduction check) |
| existing scripts changed | none | `12_verification_workbook.py` (adds an `OUTCOMES_DIR` override) |
| choices listed as made without asking | 29 | 43 |

## Results: identical in both runs

Both runs reproduced every original output exactly:

- the three tables (`recall_accuracy.md`, `recall_rules.md`, `allocation_scores.md`) are byte-identical to `results/`;
- all 12 outcome files are byte-identical to `data/derived/outcomes/`;
- the verification workbook is identical to `results/verification_with_live2.xlsx` cell by cell.

So the scores do not depend on who ran the analysis or how. That is expected, since both runs used the same
deterministic scripts with a fixed seed.

## Where the runs differ

1. **Workbook script.** For the workflow, the user chose to run `12_` unchanged; its workbook therefore checks the
   original outcome files, which step 3 had shown to be byte-identical to the workflow's. The agent edited `12_` to read its
   own outcome folder. That checks its own run more directly, but it changes a check that has already run on real
   data, and the agent did not log the change in mistakes.md (its choice 42: "No mistake was pointed out in this run").
   AGENTS.md says such a change should be logged. I am not sure whether a backward-compatible override counts as
   "changing a check"; the user decided the same question the other way for the workflow.
2. **Workbook formulas.** The workflow recalculated a copy (609 of 609 checks pass). The agent did not, because no
   spreadsheet engine was installed and it chose not to download one. It relied on its workbook being identical to the
   original instead.
3. **Figures.** The workflow made the 2 figures the user picked from 4 that I offered. The agent made 3 figures of its
   own choosing, one per topic named in its brief.

   | topic | workflow | agent |
   |---|---|---|
   | skill per round | fig 17: grouped bars, anonymised arms, no period means | fig 13: dots per round with period-mean lines, plus a panel of period means with p-values |
   | before vs after | fig 18: lollipops with values and p-values, bold for p < 0.05 | in fig 13's right panel, p-values marked "not corrected for 9 tests" |
   | recall vs rules | none (not chosen) | fig 14: model and rule accuracy per round; model accuracy where each rule is wrong, with k/n |
   | live rounds | only in fig 17 (anonymised arms) | fig 15: both arms, skill and total excess |

4. **Where plotted numbers come from.** The workflow parses the results table, so its figures show the table's rounded
   values. The agent recomputes from outcome files with 09's `scores()` and checks the result against the table
   before plotting.
5. **Significance styling.** The workflow bolds p < 0.05, a threshold plan.md does not set. The agent shows p-values
   with no threshold and notes that there is no correction for 9 tests. The agent's choice is closer to plan.md.
6. **Visual encoding.** Both used the same three colours. The agent also gave each persona its own marker shape;
   the workflow relied on colour plus a legend. In fig 14 the agent reuses the same three colours for rules R1–R3,
   which it flags itself as possibly confusing (its choice 19).

## How independent the agent run was

Less than it looks. Its brief, written by me, named the three figure topics, suggested the folder name and script
numbering, and asked for the two write-ups by name. It started from the same branch, with the same scripts and the
same `plan.md`. What it chose on its own was everything inside those limits: the chart forms, the edit to `12_`, not
recalculating the workbook, and not logging the edit. I am not sure how far a brief that named no topics would
have changed its figures.

## What the comparison suggests

- For deterministic re-scoring, both ways give the same numbers; approving each step added no accuracy there.
- The approvals mattered for **process** decisions: the workflow kept `12_` unchanged (no unlogged change to a
  check) and recalculated the workbook. The agent made the opposite call on both, and recorded the first one openly.
- The agent produced more output (3 figures, 43 listed choices) and wrote down its reasoning for each choice.
  Several of its choices are arguably closer to plan.md (no p-value threshold, both live arms shown, recall figure).
- In the workflow, choices I made inside the options I offered were never seen by the user as choices (workflow
  choices 1, 10, 17). Approving a step is not the same as reviewing every choice in it.
