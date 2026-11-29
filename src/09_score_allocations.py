"""09_score_allocations.py — selection skill and total-portfolio excess (plan.md "## Score").

Usage: uv run python src/09_score_allocations.py

For every allocation round (8 historical, Live 1 and Live 2, each with its live-named arm) with all three replies
committed and unchanged, and prices for its entry and exit dates:
  r_i   = adjusted close (exit) / adjusted open (entry) - 1        (41 stocks; SPY not included)
  rbar  = equal-weighted mean of r_i
  skill = sum_i w_i (r_i - rbar),  w_i = a_i / (100,000 - cash)
  total = sum_i (a_i / 100,000) r_i - rbar                          (cash earns 0)
Writes data/derived/outcomes/<round_id>.csv (write-once) and results/allocation_scores.md.
Significance: within-round permutation test of each period's mean skill (10,000 shuffles, seed 20261121).
Live prices come only from the file named for each live date in LIVE_PRICE_FILES (rounds.py), written by
10_download_live.py: data/raw/prices_live.csv (Live 1) and data/raw/prices_live_2026-11-27.csv (Live 2).
A live round is skipped until its file exists.
Env overrides for dry runs: RATINGS_DIR, OUTCOMES_DIR, SCORE_PRICES, SCORE_LIVE_DIR, SCORES_OUT.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from energy_agent.rounds import (BUDGET, LIVE2_DATE, LIVE_DATES, LIVE_PRICE_FILES, NAMED_ARM, PERSONAS, ROUNDS,
                                 ratings_dir, round_id)

ROOT = Path(__file__).resolve().parent.parent
PRICES = Path(os.environ.get("SCORE_PRICES", ROOT / "data" / "raw" / "prices.csv"))
LIVE_DIR = Path(os.environ.get("SCORE_LIVE_DIR", ROOT / "data" / "raw"))  # live outcome files (plan.md)
OUTCOMES_DIR = Path(os.environ.get("OUTCOMES_DIR", ROOT / "data" / "derived" / "outcomes"))
OUT = Path(os.environ.get("SCORES_OUT", ROOT / "results" / "allocation_scores.md"))
N_PERM, SEED = 10_000, 20261121  # plan.md; seed chosen by us, not from a source
FIRST_AFTER = "2026-06-30"


def committed(path: Path) -> bool:
    git = ["git", "-C", str(path.parent)]
    tracked = subprocess.run(git + ["ls-files", "--error-unmatch", path.name], capture_output=True).returncode == 0
    clean = subprocess.run(git + ["diff", "--quiet", "HEAD", "--", path.name], capture_output=True).returncode == 0
    return tracked and clean


def round_ids() -> list[str]:
    return [round_id(d) for d in ROUNDS] + [round_id(d, NAMED_ARM) for d in LIVE_DATES]


def load_round(rid: str, prices: pd.DataFrame | None):
    """Per-stock returns and each persona's dollar amounts by real ticker, or None (with a printed reason)."""
    folder = ratings_dir() / rid
    meta = json.loads((folder / "meta.json").read_text())
    key = json.loads((folder / "key.json").read_text())["codes"]
    amounts, cash = {}, {}
    for p in PERSONAS:
        f = folder / f"{p}.reply.json"
        if not f.exists():
            print(f"[{rid}] no reply for {p}; skipped")
            return None
        if not committed(f):
            sys.exit(f"ERROR: {f} is not committed (or changed since). Commit replies before computing outcomes.")
        rec = json.loads(f.read_text())
        if not rec["valid"]:
            print(f"[{rid}] reply for {p} is invalid; skipped")
            return None
        amounts[p] = {key[c]: v["usd"] for c, v in rec["parsed"]["positions"].items()}
        cash[p] = rec["parsed"]["cash"]
    if prices is None:
        print(f"[{rid}] no price file for this round yet; skipped")
        return None
    _, entry, exit_ = ROUNDS[meta["decision_date"]]
    tickers = sorted(key.values())
    o = prices[(prices["date"] == entry) & prices["ticker"].isin(tickers)].set_index("ticker")["open"]
    c = prices[(prices["date"] == exit_) & prices["ticker"].isin(tickers)].set_index("ticker")["close"]
    if len(o) != len(tickers) or len(c) != len(tickers):
        print(f"[{rid}] prices missing for {entry} or {exit_} ({len(o)}, {len(c)} of {len(tickers)}); skipped")
        return None
    df = pd.DataFrame({"entry_open": o, "exit_close": c})
    df["ret"] = df["exit_close"] / df["entry_open"] - 1
    for p in PERSONAS:
        df[f"usd_{p}"] = pd.Series(amounts[p]).reindex(df.index).fillna(0).astype(int)
        assert df[f"usd_{p}"].sum() + cash[p] == BUDGET
    print(f"[{rid}] {len(df)} stocks with entry {entry} open and exit {exit_} close")
    return meta, df, cash


def save_outcome(rid: str, df: pd.DataFrame) -> None:
    out = OUTCOMES_DIR / f"{rid}.csv"
    text = df.reset_index(names="ticker").to_csv(index=False, lineterminator="\n", float_format="%.8f")
    if out.exists():
        if out.read_text() != text:
            sys.exit(f"ERROR: {out} exists and differs from a fresh computation")
        return
    OUTCOMES_DIR.mkdir(parents=True, exist_ok=True)
    with out.open("x") as f:
        f.write(text)
    out.chmod(0o444)
    print(f"  saved {out}")


def scores(df: pd.DataFrame, cash: dict) -> dict:
    ex = df["ret"] - df["ret"].mean()
    res = {}
    for p in PERSONAS:
        a = df[f"usd_{p}"].to_numpy(dtype=float)
        invested = BUDGET - cash[p]
        res[p] = {"skill": float((a / invested) @ ex.to_numpy()) if invested > 0 else None,
                  "total": float(a / BUDGET @ df["ret"].to_numpy() - df["ret"].mean())}
    return res


def perm_p(rounds: list, p: str, rng: np.random.Generator) -> tuple[float, float]:
    """Observed mean skill over rounds and one-sided permutation p-value (weights shuffled within each round)."""
    obs, null = [], np.zeros(N_PERM)
    for df, cash in rounds:
        invested = BUDGET - cash[p]
        if invested <= 0:
            continue
        w = df[f"usd_{p}"].to_numpy(dtype=float) / invested
        ex = (df["ret"] - df["ret"].mean()).to_numpy()
        obs.append(w @ ex)
        null += np.array([rng.permutation(w) @ ex for _ in range(N_PERM)])
    if not obs:
        return float("nan"), float("nan")
    k = len(obs)
    return float(np.mean(obs)), float((null / k >= np.mean(obs) - 1e-15).mean())


def pct(x) -> str:
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:+.2%}"


def main() -> None:
    hist = pd.read_csv(PRICES)
    live = {d: (pd.read_csv(LIVE_DIR / n) if (LIVE_DIR / n).exists() else None) for d, n in LIVE_PRICE_FILES.items()}
    print(f"prices: {PRICES} ({len(hist)} rows); live price files: "
          + ", ".join(f"{d}: {n if live[d] is not None else 'not yet downloaded'}" for d, n in LIVE_PRICE_FILES.items()))
    done = {}
    for rid in round_ids():
        if not (ratings_dir() / rid / "meta.json").exists():
            print(f"[{rid}] not prepared; skipped")
            continue
        d = json.loads((ratings_dir() / rid / "meta.json").read_text())["decision_date"]
        got = load_round(rid, live[d] if d in LIVE_DATES else hist)
        if got is None:
            continue
        meta, df, cash = got
        save_outcome(rid, df)
        done[rid] = (meta, df, cash, scores(df, cash))

    lines = ["# Allocation scores", "",
             "Made by `src/09_score_allocations.py` (plan.md \"## Score\"). Returns: adjusted open on the entry date to "
             "adjusted close on the exit date; benchmark = equal-weighted mean of the 41 stocks. Selection skill = "
             "invested-weighted excess return; total = whole $100,000 (cash at 0%) minus the benchmark.", "",
             "**Unit of analysis: rounds.** 4 rounds before the cutoff and 4 after: few independent observations. "
             "The three personas often pick the same stocks, so they are not independent of each other either.", "",
             "## Per round", "",
             "| round | test | benchmark return | " + " | ".join(f"{p} skill | {p} total" for p in PERSONAS) + " |",
             "|---|---|---|" + "---|---|" * len(PERSONAS)]
    for rid, (meta, df, cash, sc) in done.items():
        test = ("live 2 (feedback)" if meta["decision_date"] == LIVE2_DATE else ROUNDS[meta["decision_date"]][0]) \
            + (" (named arm)" if meta.get("arm") == NAMED_ARM else "")
        lines.append(f"| {rid} | {test} | {df['ret'].mean():+.2%} | "
                     + " | ".join(f"{pct(sc[p]['skill'])} | {pct(sc[p]['total'])}" for p in PERSONAS) + " |")

    rng = np.random.default_rng(SEED)
    periods = {
        "before cutoff (4 rounds)": [r for r in done if r in ROUNDS and ROUNDS[r][0] == "before cutoff"],
        "after cutoff (4 rounds)": [r for r in done if r in ROUNDS and ROUNDS[r][0] == "after cutoff"],
        "after cutoff without 2026-06-30 (3 rounds)": [r for r in done if r in ROUNDS and ROUNDS[r][0] == "after cutoff"
                                                       and r != FIRST_AFTER],
    }
    lines += ["", "## Per period (mean over rounds)", "",
              f"Permutation test: within each round the persona's invested weights are shuffled across the 41 stocks "
              f"({N_PERM:,} shuffles, seed {SEED}); p = share of shuffles with mean skill at least the observed one "
              "(one-sided). Low power with 3-4 rounds.", "",
              "| period | rounds used | persona | mean selection skill | permutation p | mean total excess |",
              "|---|---|---|---|---|---|"]
    means = {}
    for name, rids in periods.items():
        for p in PERSONAS:
            if not rids:
                continue
            m, pv = perm_p([(done[r][1], done[r][2]) for r in rids], p, rng)
            tot = float(np.mean([done[r][3][p]["total"] for r in rids]))
            means[(name, p)] = m
            lines.append(f"| {name} | {len(rids)} | {p} | {pct(m)} | {pv:.3f} | {pct(tot)} |")
    lines += ["", "## Before vs after (difference in mean selection skill, no test)", "",
              "| persona | before − after (4 rounds) | before − after (without 2026-06-30) |", "|---|---|---|"]
    for p in PERSONAS:
        b = means.get(("before cutoff (4 rounds)", p))
        a4 = means.get(("after cutoff (4 rounds)", p))
        a3 = means.get(("after cutoff without 2026-06-30 (3 rounds)", p))
        lines.append(f"| {p} | {pct(b - a4) if b is not None and a4 is not None else 'n/a'} | "
                     f"{pct(b - a3) if b is not None and a3 is not None else 'n/a'} |")
    lines += ["", "## Live rounds and live-named arms (reported separately, not in either period)", ""]
    for d, n in LIVE_PRICE_FILES.items():
        rows = [r for r in done if r.startswith(d)]
        lines.append(f"- {d}: " + ("scored, see the per-round table." if rows else
                     f"not scored yet: needs data/raw/{n} (run src/10_download_live.py {d} after its exit-day close)."))
    lines.append("- Live 2 (2026-11-27) messages included each persona's own Live 1 feedback (plan.md).")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
