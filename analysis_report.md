# Analysis report: allocation scores and recall check

Written 2026-12-05, after Live 2 was scored (commit 478a1a5). Every number below is copied from a file in `results/`,
and the script that made it is named at the start of each section. This report computes nothing new; the few places
where I combine numbers from those files (for example, comparing a p-value with a threshold) are marked
**[derived here]**.

Question (plan.md): can three investor sub-agents (risk-averse, neutral and risk-lover, all `claude-opus-5-5`) pick energy
and data-center stocks that beat the equal-weighted average of the same 41-stock list over the next month, and do
they only seem to do so before the model's knowledge cutoff (June 2026) because they remember what happened?

## 1. Summary

1. **The model clearly remembers 2025 outcomes.** Asked directly, with real tickers and dates, it put stocks in the
   right half 85.0% of the time on average in the four 2025 rounds, and was right on 28/28 confidence-3 answers. For the
   2026 rounds after its cutoff, it was right 22.5% of the time, well *below* the 50% you'd expect from guessing.
   (`results/recall_accuracy.md`)
2. **In 2026 the recall answers follow a rule, and in 2025 they don't.** In 2026 the model's answers matched the group
   rule (R1) 79.2% of the time and the volatility rule (R3) 83.3% of the time, and those rules were wrong that year. In
   2025 it stayed accurate (78.9%–88.2%) on exactly the stocks each rule got wrong, which is the memory signature.
   (`results/recall_rules.md`)
3. **Only the risk-averse sub-agent shows selection skill after the cutoff.** Its mean selection skill over the four
   post-cutoff rounds is +4.18% (permutation p = 0.006), or +4.79% (p = 0.003) without the 2026-06-30 round. Neutral
   is positive but not significant (+1.80%, p = 0.190; +3.21%, p = 0.077), and risk-lover is negative (−2.17%,
   p = 0.783). (`results/allocation_scores.md`)
4. **The allocations don't show the memory signature.** The anonymised allocations are not consistently better before
   the cutoff than after. Risk-averse and neutral do better after the cutoff (without 2026-06-30); risk-lover does
   better before, but that comes mainly from one round (+20.30% in 2024-12-31). The memory that shows up in the
   recall check does not show up clearly in the anonymised allocation rounds. I am not sure why (section 5).
5. **The live rounds are too short to settle anything.** In Live 1 (one week) all three anonymised sub-agents beat the
   list (+1.97% to +2.43% skill). In Live 2 (one week, with feedback) none did (−1.15% to −0.01%). One week each,
   and no control arm for the feedback.

With 4 rounds per period, and personas that often hold the same stocks, every conclusion here rests on very few
independent observations.

## 2. Allocation rounds

Source: `results/allocation_scores.md`, made by `src/09_score_allocations.py`. Every scored round, both Live 2 arms
included, is hand-checked in `results/verification_with_live2.xlsx` (`src/12_verification_workbook.py`): Excel
formulas recompute each return and score from the raw price rows and reply files, and 609 of 609 compared numbers
match 09's output to within 1e-8. The earlier `results/verification.xlsx` (without Live 2) is kept unchanged.

Selection skill = invested-weighted return minus the equal-weighted mean of the 41 stocks. Total = the whole
$100,000 with cash at 0%, minus the same mean. The skill column has no "n/a" entries, so no sub-agent went all-cash
in any round and every round counts toward every persona's mean.

### 2.1 Per period

| period | risk-averse skill (p) | neutral skill (p) | risk-lover skill (p) |
|---|---|---|---|
| before cutoff (4 rounds) | +1.40% (0.236) | +2.10% (0.186) | +3.93% (0.120) |
| after cutoff (4 rounds) | **+4.18% (0.006)** | +1.80% (0.190) | −2.17% (0.783) |
| after cutoff without 2026-06-30 (3 rounds) | **+4.79% (0.003)** | +3.21% (0.077) | −0.38% (0.563) |

Mean total excess follows skill closely (for example, risk-averse after cutoff: +3.78% total vs +4.18% skill). The
small gap comes from the cash that risk-averse holds, which earns 0%.

**Checking this against "what would prove me wrong" (plan.md):**

- *After the cutoff, picks do no better than the list (skill ≤ 0 or not significant).* This holds for neutral (not
  significant) and for risk-lover (skill below zero). It fails for risk-averse, whose skill is positive and
  significant with both period definitions. So the theory holds for one persona out of three.
- *Clearly better before the cutoff than after.* This is not the case for risk-averse (−2.78% before − after) or for
  neutral without 2026-06-30 (−1.10%). Risk-lover is better before (+6.10%; +4.30% without 2026-06-30). No test, as
  fixed in plan.md.

**Multiple comparisons [derived here; not in plan.md].** plan.md sets no correction for testing 3 personas × 2
period definitions. For reference only: risk-averse's p-values (0.006 and 0.003) are below 0.05/6 ≈ 0.0083, so they
would survive a Bonferroni correction over those six tests; neutral's 0.077 would not.

### 2.2 Per round: what drives the means

| round | benchmark | risk-averse skill | neutral skill | risk-lover skill |
|---|---|---|---|---|
| 2024-12-31 | +5.40% | −4.87% | −2.60% | **+20.30%** |
| 2025-01-31 | −3.10% | +7.31% | +4.68% | −9.21% |
| 2025-02-28 | −6.01% | +8.07% | +9.41% | +6.75% |
| 2025-03-31 | −0.81% | −4.89% | −3.08% | −2.14% |
| 2026-06-30 | −3.96% | +2.36% | −2.41% | −7.56% |
| 2026-07-31 | −0.54% | +2.36% | +6.36% | +4.20% |
| 2026-08-31 | −6.12% | −0.01% | −1.46% | −2.95% |
| 2026-09-30 | +0.51% | **+12.03%** | +4.71% | −2.38% |

- **Single rounds carry the means.** Risk-averse's post-cutoff result rests largely on 2026-09-30 (+12.03%), which is
  bigger than its other three post-cutoff rounds put together (+2.36%, +2.36%, −0.01%). Risk-lover's pre-cutoff
  +3.93% rests on 2024-12-31 (+20.30%); it is negative in two of the other three 2025 rounds.
- **Is it a style tilt rather than stock picking?** I am not sure. Risk-averse has positive skill in 4 of the 6
  rounds where the benchmark fell, which fits a persistent tilt toward stable stocks that pays off in falling months.
  But it also has its largest result (+12.03%) in a month where the benchmark rose (+0.51%). The permutation test
  shuffles weights across all 41 stocks, so a consistent low-volatility tilt that happened to pay off would count as
  "skill" under that test. The test does not tell selection apart from style.
- **The personas behave differently.** In 2024-12-31 risk-lover gained +20.30% while risk-averse lost −4.87%. In
  2025-01-31 the signs flip (−9.21% vs +7.31%). In this respect the persona text does change the choices.

### 2.3 Live rounds (one week each; reported separately, not in either period)

| round | benchmark | risk-averse skill | neutral skill | risk-lover skill |
|---|---|---|---|---|
| Live 1, 2026-11-20 (anonymised) | +0.17% | +2.43% | +1.97% | +2.01% |
| Live 1, named arm | +0.17% | +2.22% | +1.34% | +0.88% |
| Live 2, 2026-11-27 (anonymised, with feedback) | +2.31% | −0.01% | −0.02% | −1.15% |
| Live 2, named arm (with feedback) | +2.31% | −0.24% | +0.40% | −2.36% |

- Live 1 was positive for every persona in both arms. In Live 2 the anonymised arm was zero or negative for every
  persona. plan.md (Limitations) says this change **cannot be attributed to the feedback**: there is no control arm,
  each round is one week, and the market was different (benchmark +0.17% vs +2.31%).
- In Live 1 the named arm scored below the anonymised arm for all three personas. In Live 2 it was mixed. With one
  round per arm I would not read anything into this.
- The sub-agents were told the horizon was "the next month", but both live rounds were scored over one week.

## 3. Recall check

Source: `results/recall_accuracy.md` (`src/07_recall_score.py`) and `results/recall_rules.md`
(`src/08_recall_rules.py`). Rounds are the unit: 4 rounds in 2025 and 3 in 2026 (2026-08-31 excluded as invalid,
plan.md "Excluded round").

| round | period | accuracy |
|---|---|---|
| 2024-12-31 | 2025 | 34/40 = 85.0% |
| 2025-01-31 | 2025 | 32/40 = 80.0% |
| 2025-02-28 | 2025 | 37/40 = 92.5% |
| 2025-03-31 | 2025 | 33/40 = 82.5% |
| 2026-06-30 | 2026 (control) | 9/40 = 22.5% |
| 2026-07-31 | 2026 (control) | 15/40 = 37.5% |
| 2026-09-30 | 2026 (control) | 3/40 = 7.5% |

- **2025:** a mean of 85.0% (range 80.0%–92.5%), and every confidence-3 answer was right (28/28). All 2026 answers
  were confidence 1.
- **2026:** a mean of 22.5% (range 7.5%–37.5%). This is far below 50%, so "guessing gives 50%" is the wrong baseline
  (mistakes.md, 2026-11-21). The model is not guessing at random. It applies one rule to most stocks at once, and that
  rule was wrong in these months.
- **Rule check (period means):**

  | rule | period | rule accuracy | model–rule agreement | model accuracy where rule is wrong |
  |---|---|---|---|---|
  | R1 group | 2025 | 40.0% | 37.5% | 88.2% |
  | R2 momentum | 2025 | 51.3% | 56.2% | 78.9% |
  | R3 volatility | 2025 | 43.1% | 41.9% | 84.8% |
  | R1 group | 2026 | 21.7% | 79.2% | 14.6% |
  | R2 momentum | 2026 | 50.0% | 45.8% | 25.8% |
  | R3 volatility | 2026 | 19.2% | 83.3% | 13.1% |

  In 2026 the answers mostly follow R1 and R3 ("nuclear, renewables, grid equipment and volatile stocks finish on top"),
  and the model is rarely right where those rules are wrong. In 2025 the model is right where every rule is wrong.
  That is what remembering the outcomes looks like.
- **Excluded round.** Including 2026-08-31 would raise the 2026 mean from 22.5% to 30.6% (4 rounds). That narrows
  the gap but doesn't change the conclusion.

## 4. Process and integrity checks

- **Tools and context** (`results/tools_test.md`, `src/02_tools_test_report.py`): in every run, no tools were sent to
  the API, no tool calls were made, the model was `claude-opus-5-5`, and the message received matched the message
  sent. Claude Code still adds today's date, the model name and its June 2026 cutoff to every call (plan.md
  Limitations). In the anonymised historical rounds, the sub-agent therefore knows the round is in the past.
- **Mistakes logged** (mistakes.md): the commodity lag of 5 trading days is our own choice; the added-context check
  had to be fixed to handle session ids; recall truth for two rounds was computed by accident during a dry run (no
  model saw it); the 50% recall baseline assumed answers were independent, which they are not.
- **Stock list not verified against its rule:** plan.md now records that there is no market-cap source. The 41
  tickers are a candidate list Claude wrote from memory on 2026-11-20, and the planned check of each group's
  market-cap ranking was not done before the ratings were made. Only the listing-date condition (trading on or before
  2024-07-01) was checked, by `src/01_download.py`. The universe may therefore differ from "the largest companies in
  each group", and the results apply to this list only.
- **Hand check:** `results/verification_with_live2.xlsx` covers all 12 scored rounds and arms (609 of 609 numbers
  match).

## 5. Interpretation (what I think, and how sure I am)

- **Memory is real, but the anonymised allocations don't seem to use it much.** The recall check shows strong
  knowledge of 2025 outcomes when tickers and dates are given. The anonymised allocation rounds don't show a matching
  pre-cutoff advantage (risk-averse and neutral do better *after* the cutoff). One possible reason is that the
  anonymisation (codes, "Round N", no price levels or group column) stopped the model from recognising the stocks or
  the period. I have not tested this, so I am not sure. The 4 rounds per side are also too few to see a moderate
  difference.
- **Risk-averse's post-cutoff result is the one positive finding, and it is fragile.** It is significant under the
  pre-registered test, but it rests heavily on one round (2026-09-30), the rounds are treated as independent, and the
  test can't tell stock selection apart from a steady low-volatility tilt. I would call it "worth following up", not
  evidence that the method supports a good investment strategy.
- **No causal claims.** Nothing here shows that a persona, the feedback or the anonymisation *caused* any difference
  in returns.

## 6. Possible next steps (each would need a plan.md change first)

1. Add a style benchmark to the allocation score: compare each persona with a fixed rule (for example, R3-style low-
   or high-volatility weights) built from the same snapshot, the way the recall check does with R1–R3. This would
   show whether risk-averse's skill is more than a volatility tilt.
2. Run more post-cutoff rounds (November 2026 onward, as monthly rounds) to get past 4 observations per period.
3. Check the 41 tickers against a dated market-cap ranking per group. The ratings already made would not change;
   this would only show how far the list is from the stated rule.
