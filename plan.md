# plan.md

## Question

Can three investor sub-agents with different attitudes to risk (risk-averse, neutral and risk-lover) pick energy and
data-center stocks that do better than the rest of the same stock list over the following month?

## The real problem

The AI (Claude Opus, model ID `claude-opus-5-5`) has already seen stock prices up to its knowledge cutoff (end of June 2026). On periods before the cutoff, a good
result could mean it is remembering what happened, not predicting it. Only periods after the cutoff show whether it can
actually predict, and therefore whether it can support a good investment strategy.

## Theory

The sub-agents will pick well both before and after the cutoff. After the cutoff, the price, volume and commodity data I
provide will be enough for them to choose stocks that beat the rest of the list.

## What would prove me wrong

- After the cutoff, the stocks the sub-agents allocate to do no better than the average of the whole list
  (skill at or below zero, or not statistically significant).
- The sub-agents do clearly better before the cutoff than after it. That would mean the good pre-cutoff results came
  from memory, not from the data I gave them.

## Score

For stock $i$ in round $t$, $r_{i,t}$ is its return from the decision date to the end of the round, and
$\bar{r}_{U,t}$ is the average return of all stocks in the list.

Each sub-agent $p$ splits \$100,000 across the stocks and cash in round $t$: $a_{p,i,t}$ dollars in stock $i$ and
$c_{p,t}$ in cash. Cash earns 0. The invested weights $w_{p,i,t} = a_{p,i,t} / (100{,}000 - c_{p,t})$ sum to 1.

**Main score (selection skill):**

$$\text{skill}_{p} = \frac{1}{T_p}\sum_{t}\sum_{i} w_{p,i,t}\left(r_{i,t} - \bar{r}_{U,t}\right)$$

where $T_p$ counts the rounds in which $p$ invested any money. All-cash rounds are excluded and reported.

**Secondary score (total portfolio):**

$$\text{total}_{p} = \frac{1}{T}\sum_{t}\left(\sum_{i} \frac{a_{p,i,t}}{100{,}000}\, r_{i,t} - \bar{r}_{U,t}\right)$$

**Computation.** For each persona $p$ and round $t$: $r_{i,t}$ = adjusted close on the exit date / adjusted open on
the entry date − 1. $\bar r_{U,t}$ = the equal-weighted mean of the 41 stocks (SPY is not included). The round's
selection skill is $\sum_i w_{p,i,t}(r_{i,t} - \bar r_{U,t})$, and its total-portfolio excess is
$\sum_i \tfrac{a_{p,i,t}}{100{,}000} r_{i,t} - \bar r_{U,t}$. Outcomes are computed only from reply files that are
committed and unchanged.

**Unit of analysis.** Rounds. Results are reported round by round. Each period's value is the mean over its rounds:
4 before the cutoff, 4 after, and 3 after when the 2026-06-30 round is dropped. The live round and the live-named arm
are reported separately and are not part of either period.

**Significance test (fixed before computing).** A within-round permutation test for each persona and period. The
statistic is the period's mean selection skill. Under the null hypothesis of no selection skill, each round's set of
invested weights is shuffled at random across that round's 41 stocks, independently in each round: 10,000 shuffles,
seed 20261121 (a number chosen by us, not from a source). The one-sided p-value is the share of shuffles whose
statistic is at least the observed one. Shuffling within a round keeps that round's spread of returns and the way its
stocks move together, so the answer-independence problem from the recall check doesn't arise. It still treats rounds
as independent of each other, and the three personas are not independent of one another, since they often pick the
same stocks. With 4 rounds per period the test has little power, and I am not sure a non-significant result means
much.

**Before vs after.** Reported as the difference in mean skill, with no test. With 4 rounds on each side, any test
would be unreliable.

**Live prices.** `data/raw/` is never modified. After the close on 2026-11-27, a new script downloads adjusted daily
prices for 2026-11-23 to 2026-11-27 into a new file, `data/raw/prices_live.csv`. The live round's entry and exit prices
both come from that one file. A download made later re-adjusts earlier prices for dividends, so mixing two files could
shift returns slightly. Cash earns 0%.

## Tests

1. **Before the cutoff:** monthly rounds in early 2025, a period already in the AI's training data.
2. **After the cutoff:** monthly rounds from July to October 2026. Because the first round starts only a month after the
   cutoff, I also report the result without it.
3. **Live forward test:** allocations made on Friday 20 November 2026 data and committed to git before markets open on
   Monday 23 November, then compared with real prices at the close on Friday 27 November.
4. I check the results myself against the real prices, not the agent, and record in mistakes.md where the agent went wrong.

All historical and live rounds are anonymised: "Round N" instead of dates, codes A01..A41 (new seeded shuffle per
round) instead of tickers, and no group column. The one exception is the extra live-named arm (see "## Rounds").

## Rounds

Same timing in every round:

- **Decision date $t$:** the last trading day of the month (SPY calendar). The table uses data up to and including
  the close on $t$.
- **Entry:** the adjusted open on the next trading day (allocations are made after the close).
- **Exit:** the adjusted close on the last trading day of the holding period.
- **Return:** $r_{i,t} = \text{close}_{\text{exit}} / \text{open}_{\text{entry}} - 1$, using adjusted prices.

| test | decision date | holding period |
|---|---|---|
| Before cutoff | 2024-12-31 | 2025-01-02 → 2025-01-31 |
| | 2025-01-31 | 2025-02-03 → 2025-02-28 |
| | 2025-02-28 | 2025-03-03 → 2025-03-31 |
| | 2025-03-31 | 2025-04-01 → 2025-04-30 |
| After cutoff | 2026-06-30 | 2026-07-01 → 2026-07-31 (also reported without this round) |
| | 2026-07-31 | 2026-08-03 → 2026-08-31 |
| | 2026-08-31 | 2026-09-01 → 2026-09-30 |
| | 2026-09-30 | 2026-10-01 → 2026-10-30 |
| Live | 2026-11-20 | 2026-11-23 open → 2026-11-27 close |
| Live 2 (with feedback) | 2026-11-27 | 2026-11-30 open → 2026-12-04 close |

"Round N" labels use a seeded random order of 1–9, not time order, so the label does not reveal which round is latest.

**Live-named arm (live round only).** The same 2026-11-20 snapshot is sent a second time with real tickers and the
group column, still labelled "Round 9" with no date. It runs after all three anonymised live calls are saved, in new
sessions, and both arms are committed before 2026-11-23 14:30 UTC. Both arms are scored in the same way. Only the
anonymised live round enters the before/after comparison; the live-named arm is reported separately.

**Live 2 (with feedback).** A second live round, added on 2026-11-28 after Live 1 was scored. It is labelled
"Round 10"; labels 1–9 are unchanged. Data: a new full download from 2024-07-01 to 2026-11-27 into new files,
`data/raw/prices_2026-11-27.csv` and `data/raw/commodities_2026-11-27.csv`; the Live 2 snapshot uses only these files,
with the same columns and commodity lag as every other round. Each sub-agent's message adds a feedback block on its
own Live 1 result, before the table: its portfolio return (cash at 0%), the equal-weighted return of all 41 stocks,
and each holding's dollar amount and return over Live 1's holding period, labelled as in the Live 2 table, with no
dates. The anonymised arm gets feedback from the anonymised Live 1, and the live-named arm from the named Live 1. The
feedback comes from the committed Live 1 outcome files, and every value in it is dated on or before 2026-11-27. The
live-named arm runs again after the anonymised arm; both are committed before 2026-11-30 14:30 UTC. Outcome prices:
after the 2026-12-04 close, a new file `data/raw/prices_live_2026-11-27.csv`. Live 2 is reported separately and is not
part of either period.

## Snapshot columns

One row per stock as of the close on $t$. Returns and ratios only, rounded to 4 decimals; no price levels, no group
column.

| column | definition |
|---|---|
| `code` | A01–A41, new seeded shuffle each round |
| `ret_5d`, `ret_21d`, `ret_63d` | close$_t$ / close$_{t-k}$ − 1 |
| `vol_21d` | standard deviation of the last 21 daily log returns × √252 |
| `drawdown_63d` | largest peak-to-trough drop within the last 63 trading days |
| `from_high_63d` | close$_t$ / highest close of the last 63 trading days − 1 |
| `volume_change` | average volume of the last 5 days / average of the 63 days before those − 1 |
| `spy_ret_21d` | SPY 21-day return (same value in every row) |
| `oil_ret_21d`, `gas_ret_21d` | 21-day change in WTI (DCOILWTICO) and Henry Hub (DHHNGSP) (same value in every row) |

Commodity values: the last value dated at least 5 SPY trading days before $t$, in every round, because FRED publishes
these series a few days late. The number 5 is our choice, not a published delay. The 21-day commodity change therefore
covers $t-26$ to $t-5$, not the same window as the stock columns. Historical rounds use today's FRED file, which may
contain later revisions.

## Recall check

**Purpose.** Measure directly what the model remembers about these stocks, with no data given.

**Calls.** One call per historical round (the four 2025 rounds and the four post-cutoff 2026 rounds; not the live
round) to a fourth agent, "recall". Like the other three, it runs in `~/energy-ratings/` with
`claude -p --agent recall --model claude-opus-5-5 --tools ""`. The message shows the real start and end dates of the
round's holding period and the 41 real tickers, in alphabetical order. It contains no snapshot and no numbers.

**Answer.** For every ticker: "top" or "bottom" half of the 41 stocks by return over that period, with a confidence
of 1, 2 or 3. JSON only; every ticker answered exactly once.

**Truth.** Return from the adjusted open on the entry date to the adjusted close on the exit date, the same as the
allocation rounds. The 41 stocks are ranked by return. The median stock is left out, so exactly 20 are "top" and 20
"bottom" (40 scored answers per round). Truth is computed only after the recall replies are saved and committed.

**Score.** Accuracy per round and per period (2025 vs post-cutoff 2026), and for confidence-3 answers only. Pure
guessing gives 50%. Each is tested against 50% with a two-sided binomial test. The 40 answers in a round are not
independent, since stocks in the same group move together, so the p-values are likely too small; I am not sure by how
much.

**Control.** The post-cutoff rounds are the control: the model cannot know those outcomes, so their accuracy shows
what guessing (plus any general rule of thumb) looks like. The July 2026 round starts the day after the cutoff month
ends.

**Logging and checks.** Same as the allocation rounds: write-once files in
`data/derived/ratings/<decision_date>_recall/`, and checks that there were no tool calls, that the model was
`claude-opus-5-5`, that the message received is identical to the one saved, and that every ticker was answered once.
Real dates and tickers in this message are intended.

**Rule check (defined before computing anything).** For each recall round, three fixed rules each label every stock
"top" or "bottom", using only data on or before the decision date $t$:

- **R1, group rule:** "top" = Nuclear and fuel, Renewables and storage, Power, grid and cooling equipment (18 stocks);
  "bottom" = all others (23). The same in every round.
- **R2, momentum rule:** rank the 41 stocks by `ret_63d` in that round's snapshot (close$_t$ / close$_{t-63}$ − 1);
  ranks 1–20 = "top", ranks 21–41 = "bottom".
- **R3, volatility rule:** rank the 41 stocks by `vol_21d` in that round's snapshot, highest first; ranks 1–20 =
  "top", ranks 21–41 = "bottom".

Ties are broken alphabetically by ticker. All measures use the same 40 scored stocks as the recall truth (median stock
left out). Reported per round and per rule: rule accuracy vs truth; model–rule agreement (share of the 40 answers where
the model matches the rule); and model accuracy on the stocks where the rule is wrong (k of n). If the model only
follows a rule, its accuracy on the stocks that rule gets wrong is near 0%; if it remembers outcomes, it stays high.

**Unit of analysis.** Rounds, not answers. There are only 4 rounds before the cutoff and 3 after (2026-08-31 is
excluded as invalid), so these are 7 observations, too few for a reliable test. Results are shown round by round, with
per-period means of the per-round values. Answer-level binomial p-values appear only in an appendix labelled
"overstated: answers are not independent".

**Confidence.** Every 2026 answer was confidence 1, so the confidence-3 comparison exists only for 2025.

**Excluded round: 2026-08-31 (holding 2026-09-01 → 2026-09-30).** Why it is invalid: the recall persona says
"Return JSON only, with no text before or after it". The validator, committed before any recall call (7314c40),
accepts a reply that is pure JSON or a single fenced JSON block and nothing else. This reply began with two sentences
of prose (the model saying it could not know the returns because September 2026 is after its June 2026 cutoff, and
describing the rule it used), followed by a fenced JSON block with all 41 answers at confidence 1. The validator marked
it invalid automatically when it was recorded (2026-11-21 14:53 UTC); the replies were committed with that status in
40c500e. When it was decided: the user chose to exclude it (rather than accept the JSON block) after seeing the reply
text and its answer counts, but before any truth or score had been computed for any recall round; the first score was
computed in 54ead5c. Its score was never seen before the decision. Its prose was later used, as a description only,
to suggest the rules R1–R3. For completeness, its accuracy and rule-check values are computed from the JSON block and
reported in an appendix of results/recall_accuracy.md and results/recall_rules.md, labelled "excluded", and kept out
of every headline number and per-period mean.

## Stock list

Rule: largest US-listed companies by market cap in each group, trading on or before 2024-07-01.
Market-cap source and date: none. The 41 tickers are a candidate list written from memory by Claude on 2026-11-20. The planned check of each group's market-cap ranking (companiesmarketcap.com) was not done before the ratings were made, so the list was not verified against the rule above. Only the listing-date condition was checked, by 01_download.py, which flags any ticker whose prices start after 2024-07-01.

Utilities and power producers: NEE, SO, DUK, VST, NRG, AEP
Nuclear and fuel: CEG, CCJ, BWXT, LEU, SMR, OKLO
Oil and gas producers: XOM, CVX, COP, EOG, OXY, FANG
Natural gas and midstream: WMB, KMI, LNG, OKE, EQT, TRGP
Renewables and storage: FSLR, ENPH, BEP, NXT, FLNC, ARRY
Data-center REITs and operators: EQIX, DLR, IRM, AMT, APLD
Power, grid and cooling equipment: GEV, VRT, ETN, PWR, HUBB, NVT

## The sub-agents

- **Risk-averse:** prefers stable, low-volatility stocks; avoids anything that has swung sharply.
- **Neutral:** balances expected return against risk.
- **Risk-lover:** willing to buy volatile stocks if it sees strong upside.

All three see exactly the same data for each round and return a \$100,000 split across stocks and cash, with a one-line reason per position.

The persona wording lives in `.claude/agents/` (`risk-averse.md`, `neutral.md`, `risk-lover.md`), not in `src/prompts/`.

## Limitations

**Context added by Claude Code.** Each rating call runs `claude -p` in a separate folder (`~/energy-ratings/`) with no
instructions, git repository or data, and with all tools off. Even so, Claude Code adds context of its own: today's
date, the model's name and knowledge cutoff (June 2026), basic environment details (folder path, operating system) and
the user's email address (results/tools_test.md, Run 2). This context is saved for every call, with the email redacted
(`<persona>.added_context.json`), and it is identical for all three sub-agents. As a result, in the anonymised
historical rounds a sub-agent knows that the present is later than the round, though not the round's date. I am not
sure whether this changes its choices. It reveals no prices or news from after the decision date.

**Live-test horizon.** The personas are told the money is invested "for the next month", and the persona text is the
same in every round. The live round is scored over one week (2026-11-23 open to 2026-11-27 close), so its horizon
differs from the one the sub-agents were told. The same applies to Live 2.

**Live 2 feedback.** Feedback is a new treatment with no control arm, and Live 2 is one week, so a change from Live 1
to Live 2 cannot be attributed to the feedback. Per-holding feedback may also nudge the sub-agents toward last week's
winners or away from last week's losers.
