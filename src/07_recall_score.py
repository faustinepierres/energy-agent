"""07_recall_score.py — truth and accuracy for the recall check (plan.md "## Recall check").

Usage: uv run python src/07_recall_score.py

Refuses to compute anything unless every recall reply file it uses is committed to git and unchanged
(ratings are saved and committed before outcomes). For each recall round:
  return_i = adjusted close on the exit date / adjusted open on the entry date - 1
  the 41 stocks are ranked by return; the median stock (rank 21) is left out, so exactly 20 are "top"
  and 20 "bottom"; accuracy = share of the 40 answers that match.
Reports accuracy per round, per period (2025 vs post-cutoff 2026), and for confidence-3 answers only,
each with a two-sided binomial test against 50%. Writes results/recall_accuracy.md.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
from scipy.stats import binomtest

from energy_agent.rounds import RECALL_DATES, RECALL_PERSONA, ROUNDS, ratings_dir

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get("RECALL_OUT", ROOT / "results" / "recall_accuracy.md"))
PERIOD = {"before cutoff": "2025 (before cutoff)", "after cutoff": "2026 (after cutoff, control)"}


def committed(path: Path) -> bool:
    """True if the file is tracked by the git repo that holds it and unchanged since the last commit."""
    git = ["git", "-C", str(path.parent)]
    tracked = subprocess.run(git + ["ls-files", "--error-unmatch", path.name], capture_output=True).returncode == 0
    clean = subprocess.run(git + ["diff", "--quiet", "HEAD", "--", path.name], capture_output=True).returncode == 0
    return tracked and clean


def truth(prices: pd.DataFrame, entry: str, exit_: str, tickers: list[str]) -> pd.DataFrame:
    o = prices[(prices["date"] == entry) & prices["ticker"].isin(tickers)].set_index("ticker")["open"]
    c = prices[(prices["date"] == exit_) & prices["ticker"].isin(tickers)].set_index("ticker")["close"]
    assert len(o) == len(c) == len(tickers), f"missing prices on {entry} or {exit_}"
    r = (c / o - 1).rename("ret").to_frame()
    r["rank"] = r["ret"].rank(ascending=False, method="first").astype(int)  # 1 = best
    n = len(r)
    median_rank = (n + 1) // 2 if n % 2 else None
    r["truth"] = ["excluded" if k == median_rank else ("top" if k <= n // 2 else "bottom") for k in r["rank"]]
    return r


def test(k: int, n: int) -> str:
    if n == 0:
        return "n/a"
    return f"{k}/{n} = {k / n:.1%} (p = {binomtest(k, n, 0.5).pvalue:.3f})"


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
        tr = truth(prices, entry, exit_, tickers)
        ans = pd.DataFrame(rec["parsed"]["answers"]).T
        df = tr.join(ans)
        scored = df[df["truth"] != "excluded"]
        print(f"[{d}] {len(df)} tickers -> excluded median {df.index[df['truth'] == 'excluded'].tolist()} -> {len(scored)} scored")
        df = df.assign(round=d, period=PERIOD[test_name], correct=df["half"] == df["truth"])
        per_ticker.append(df)
        s = df[df["truth"] != "excluded"]
        c3 = s[s["confidence"] == 3]
        rows.append({"round": d, "period": PERIOD[test_name], "holding": f"{entry} → {exit_}",
                     "accuracy": test(int(s["correct"].sum()), len(s)),
                     "confidence 3 only": test(int(c3["correct"].sum()), len(c3)),
                     "answered top": f"{(s['half'] == 'top').sum()}/{len(s)}"})
    if not rows:
        sys.exit("no valid, committed recall replies yet")
    allt = pd.concat(per_ticker)
    allt = allt[allt["truth"] != "excluded"]
    lines = ["# Recall check", "",
             "Made by `src/07_recall_score.py`. Truth = top or bottom half of the 41 stocks by return from the entry "
             "open to the exit close (adjusted); the median stock is left out, so 20 are top and 20 bottom. "
             "Two-sided binomial test against 50%. The 40 answers in a round are not independent (stocks in the same "
             "group move together), so the p-values are likely too small; I am not sure by how much.", "",
             "## Per round", "", "| round | period | holding | accuracy | confidence 3 only | answered top |",
             "|---|---|---|---|---|---|"]
    lines += [f"| {r['round']} | {r['period']} | {r['holding']} | {r['accuracy']} | {r['confidence 3 only']} | {r['answered top']} |" for r in rows]
    lines += ["", "## Per period", "", "| period | rounds | accuracy | confidence 3 only |", "|---|---|---|---|"]
    for period, g in allt.groupby("period", sort=False):
        c3 = g[g["confidence"] == 3]
        lines.append(f"| {period} | {g['round'].nunique()} | {test(int(g['correct'].sum()), len(g))} | "
                     f"{test(int(c3['correct'].sum()), len(c3))} |")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
