"""07_recall_score.py — truth and accuracy for the recall check (plan.md "## Recall check").

Usage: uv run python src/07_recall_score.py

Refuses to compute anything unless every recall reply file it uses is committed to git and unchanged
(ratings are saved and committed before outcomes). For each recall round:
  return_i = adjusted close on the exit date / adjusted open on the entry date - 1
  the 41 stocks are ranked by return; the median stock (rank 21) is left out, so exactly 20 are "top"
  and 20 "bottom"; accuracy = share of the 40 answers that match.
Reports accuracy per round, per period (2025 vs post-cutoff 2026), and for confidence-3 answers only,
with rounds as the unit; answer-level binomial tests only in an appendix labelled overstated.
Writes results/recall_accuracy.md.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
from scipy.stats import binomtest

from energy_agent.rounds import (EXCLUDED_RECALL, RECALL_DATES, RECALL_PERSONA, ROUNDS, excluded_recall_answers,
                                 ratings_dir, recall_truth)

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get("RECALL_OUT", ROOT / "results" / "recall_accuracy.md"))
PERIOD = {"before cutoff": "2025 (before cutoff)", "after cutoff": "2026 (after cutoff, control)"}


def committed(path: Path) -> bool:
    """True if the file is tracked by the git repo that holds it and unchanged since the last commit."""
    git = ["git", "-C", str(path.parent)]
    tracked = subprocess.run(git + ["ls-files", "--error-unmatch", path.name], capture_output=True).returncode == 0
    clean = subprocess.run(git + ["diff", "--quiet", "HEAD", "--", path.name], capture_output=True).returncode == 0
    return tracked and clean




def acc(k: int, n: int) -> str:
    return "n/a" if n == 0 else f"{k}/{n} = {k / n:.1%}"


def pval(k: int, n: int) -> str:
    return "n/a" if n == 0 else f"{binomtest(k, n, 0.5).pvalue:.3f}"


def main() -> None:
    # dry runs must point RECALL_PRICES at a fake prices file (AGENTS.md, Leak prevention)
    prices = pd.read_csv(os.environ.get("RECALL_PRICES", ROOT / "data" / "raw" / "prices.csv"))
    rows, per_ticker = [], []
    for d in RECALL_DATES:
        f = ratings_dir() / f"{d}_recall" / f"{RECALL_PERSONA}.reply.json"
        if not f.exists():
            print(f"[{d}] no recall reply; skipped")
            continue
        if not committed(f):
            sys.exit(f"ERROR: {f} is not committed (or changed since). Commit recall replies before computing truth.")
        rec = json.loads(f.read_text())
        if not rec["valid"]:
            print(f"[{d}] reply marked invalid ({rec['errors']}); skipped")
            continue
        test_name, entry, exit_ = ROUNDS[d]
        tickers = sorted(rec["parsed"]["answers"])
        tr = recall_truth(prices, entry, exit_, tickers)
        ans = pd.DataFrame(rec["parsed"]["answers"]).T
        df = tr.join(ans)
        scored = df[df["truth"] != "excluded"]
        print(f"[{d}] {len(df)} tickers -> excluded median {df.index[df['truth'] == 'excluded'].tolist()} -> {len(scored)} scored")
        df = df.assign(round=d, period=PERIOD[test_name], correct=df["half"] == df["truth"])
        per_ticker.append(df)
        s = df[df["truth"] != "excluded"]
        c3 = s[s["confidence"] == 3]
        rows.append({"round": d, "period": PERIOD[test_name], "holding": f"{entry} → {exit_}",
                     "k": int(s["correct"].sum()), "n": len(s), "k3": int(c3["correct"].sum()), "n3": len(c3),
                     "answered top": f"{(s['half'] == 'top').sum()}/{len(s)}"})
    if not rows:
        sys.exit("no valid, committed recall replies yet")
    allt = pd.concat(per_ticker)
    allt = allt[allt["truth"] != "excluded"]
    lines = ["# Recall check", "",
             "Made by `src/07_recall_score.py`. Truth = top or bottom half of the 41 stocks by return from the entry "
             "open to the exit close (adjusted); the median stock is left out, so 20 are top and 20 bottom.", "",
             "**Unit of analysis: rounds.** The 40 answers in a round are not independent (stocks in the same group "
             "move together, and one rule can decide most answers at once), so each round is one observation. There "
             f"are only {sum(r['period'].startswith('2025') for r in rows)} rounds before the cutoff and "
             f"{sum(not r['period'].startswith('2025') for r in rows)} after (2026-08-31 excluded as invalid): too few "
             "for a reliable test. Every 2026 answer was confidence 1, so the confidence-3 column exists only for 2025.",
             "", "## Per round", "", "| round | period | holding | accuracy | confidence 3 only | answered top |",
             "|---|---|---|---|---|---|"]
    lines += [f"| {r['round']} | {r['period']} | {r['holding']} | {acc(r['k'], r['n'])} | {acc(r['k3'], r['n3'])} | "
              f"{r['answered top']} |" for r in rows]
    lines += ["", "## Per period (mean of per-round accuracies)", "", "| period | rounds | mean accuracy | lowest | highest |",
              "|---|---|---|---|---|"]
    for period in dict.fromkeys(r["period"] for r in rows):
        a = [r["k"] / r["n"] for r in rows if r["period"] == period]
        lines.append(f"| {period} | {len(a)} | {sum(a) / len(a):.1%} | {min(a):.1%} | {max(a):.1%} |")
    lines += ["", "## Appendix: answer-level binomial tests (overstated: answers are not independent)", "",
              "Two-sided binomial test against 50%, treating every answer as independent. Because answers move "
              "together, these p-values are too small; they are kept only for the record.", "",
              "| scope | accuracy | p | confidence 3 only | p |", "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['round']} | {acc(r['k'], r['n'])} | {pval(r['k'], r['n'])} | {acc(r['k3'], r['n3'])} | {pval(r['k3'], r['n3'])} |")
    for period, g in allt.groupby("period", sort=False):
        c3 = g[g["confidence"] == 3]
        k, n, k3, n3 = int(g["correct"].sum()), len(g), int(c3["correct"].sum()), len(c3)
        lines.append(f"| {period}, all answers pooled | {acc(k, n)} | {pval(k, n)} | {acc(k3, n3)} | {pval(k3, n3)} |")
    for d, why in EXCLUDED_RECALL.items():
        f = ratings_dir() / f"{d}_recall" / f"{RECALL_PERSONA}.reply.json"
        if not committed(f):
            sys.exit(f"ERROR: {f} is not committed (or changed since).")
        test_name, entry, exit_ = ROUNDS[d]
        ans = pd.DataFrame(excluded_recall_answers(d)).T
        df = recall_truth(prices, entry, exit_, sorted(ans.index)).join(ans)
        s_ = df[df["truth"] != "excluded"]
        k = int((s_["half"] == s_["truth"]).sum())
        print(f"[{d}] EXCLUDED round, appendix only: {len(s_)} scored")
        lines += ["", f"## Appendix: excluded round {d} ({why})", "", "Excluded from every headline number and per-period mean above. Why: the reply had prose before its JSON "
                  "block, which the validator (committed before any recall call) rejects; the user decided to exclude it "
                  "before any recall score had been computed (plan.md, 'Excluded round'). Reported here so the exclusion "
                  "can be checked. Answers read from the JSON block inside the reply.", "",
                  "| round | period | holding | accuracy | confidence 3 only | answered top |", "|---|---|---|---|---|---|",
                  f"| {d} (excluded) | {PERIOD[test_name]} | {entry} → {exit_} | {acc(k, len(s_))} | n/a (all confidence "
                  f"{sorted(set(s_['confidence']))}) | {(s_['half'] == 'top').sum()}/{len(s_)} |",
                  "", "With this round included, the 2026 mean of per-round accuracies would be "
                  f"{(sum(r['k'] / r['n'] for r in rows if not r['period'].startswith('2025')) + k / len(s_)) / (sum(not r['period'].startswith('2025') for r in rows) + 1):.1%} "
                  f"over {sum(not r['period'].startswith('2025') for r in rows) + 1} rounds, instead of "
                  f"{sum(r['k'] / r['n'] for r in rows if not r['period'].startswith('2025')) / sum(not r['period'].startswith('2025') for r in rows):.1%} "
                  f"without it. " + ("Excluding it therefore lowers the 2026 mean and widens the gap between the two "
                  "periods, in the direction that favours the memory reading."
                  if k / len(s_) > sum(r['k'] / r['n'] for r in rows if not r['period'].startswith('2025')) / sum(not r['period'].startswith('2025') for r in rows)
                  else "Excluding it therefore raises the 2026 mean and narrows the gap between the two periods.")]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
