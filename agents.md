# AGENTS.md

## Starter rules (from the brief)
- Never modify anything in data/raw/.
- After every filter, merge or drop, print the number of rows and the reason.
- Every number in a write-up comes from a file in results/; name the script that made it.
- Follow plan.md. Ask before changing anything in it, and list every analysis choice you make.
- Fix random seeds, and log the prompt, output and model name of every model call.
- No causal claims unless the design supports them. Say "I am not sure" when you are not.

## Sub-agents (risk-averse, neutral, risk-lover)
- A "sub-agent" is one persona run as its own Claude Code session in the clean folder ~/energy-ratings/ (variant 2A): `claude -p --agent <persona> --model claude-opus-5-5 --tools "" --session-id <uuid>`, with the round message on stdin. Run it only through `src/04_log_ratings.py call`.
- ~/energy-ratings/ holds only .claude/agents/<persona>.md (identical to the project's files) and, during a call, the round's message.txt. No CLAUDE.md, AGENTS.md, git repository or data.
- Every sub-agent runs on claude-opus-5-5. Log the model name it actually used (from its transcript); if it differs, stop and tell me.
- A sub-agent only sees its persona file and the round message (Round N + anonymised snapshot), plus the context Claude Code adds, which is recorded for every call. Never give it prices, returns or news dated after the decision date.
- All three sub-agents get exactly the same message in a round. Only their persona text differs. Exception, Live 2 only (plan.md): each message also carries that sub-agent's own feedback block; everything else is identical.
- A fourth agent, `recall`, is used only for the recall check (plan.md); it gets its own message and is run only through `src/06_recall.py`.
- Each sub-agent returns JSON: a split of $100,000 across the stocks and cash, whole dollars summing to exactly 100,000, with a one-line reason per position.
- Save prompts and outputs to data/derived/ratings/. Never edit a ratings file after it is saved.

## Leak prevention
- Every snapshot script checks that the latest date it uses is on or before the decision date, and prints that date.
- Do not search the web for stock prices, news or analyst views during this project.
- Ratings for a round are saved before any outcome for that round is computed.
- Snapshots shown to sub-agents contain only returns and ratios, never price levels.
- Every data-timing rule (lag, window, calendar) is written in plan.md with its reason and its effect on each round before a script uses it. Label any number chosen without a source as such.
- Dry runs of any outcome or truth script use fake prices, never the real outcome data for a round whose replies are not yet committed.

## Working habits
- Scripts in src/ are numbered in run order (01_, 02_, ...). One script per table or figure in results/.
- Query data with code; never paste raw price files into the conversation.
- Use adjusted prices for returns.
- When I point out a mistake, add it to mistakes.md: what went wrong, how I found it, and the rule added here.
- Before the first real run of a check, test it on real tool output, not only on fakes. If a check is changed after it has run on real data, log the change in mistakes.md and keep the original saved files.
- Before using a chance baseline or a test, state what it assumes is independent. When answers can move together (same group, same rule, same round), use the round as the unit, and label any answer-level p-value as overstated.
- Every input check that plan.md describes (stock list, data sources) is done, and its result written in plan.md, before the first rating call. No placeholder ("TO BE FILLED IN") may remain in plan.md when a model call is made.
