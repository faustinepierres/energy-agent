"""03_snapshots.py — build the table for each decision date (plan.md "## Snapshot columns").

Usage: uv run python src/03_snapshots.py [decision_date ...]   (default: every round in plan.md)

Writes data/derived/snapshots/<decision_date>.csv (write-once, read-only) with columns
  ticker, group, ret_5d, ret_21d, ret_63d, vol_21d, drawdown_63d, from_high_63d, volume_change,
  spy_ret_21d, oil_ret_21d, gas_ret_21d
ticker and group are dropped/replaced by 04_log_ratings.py before anything is shown to a sub-agent.
Leak guard: prices and commodities are cut to dates <= the decision date BEFORE any calculation;
the latest date used is printed and asserted. Commodity values use the last value dated at least
5 trading days before the decision date. Env override for dry runs: SNAPSHOTS_DIR.
"""

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from energy_agent.rounds import ROUNDS, SNAPSHOT_SOURCES, stock_groups

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = Path(os.environ.get("SNAPSHOTS_DIR", ROOT / "data" / "derived" / "snapshots"))
RAW_DIR = Path(os.environ.get("SNAPSHOT_RAW_DIR", ROOT / "data" / "raw"))  # Live 2 reads its own files (plan.md)
BENCHMARK = "SPY"
COMMODITY_LAG = 5  # trading days
N_HIST = 63 + 5    # rows needed per stock (volume_change uses 5 + 63 days)


def stock_features(g: pd.DataFrame) -> dict:
    c, v = g["close"].to_numpy(), g["volume"].to_numpy(dtype=float)
    last63 = c[-63:]
    logret21 = np.diff(np.log(c[-22:]))
    return {
        "ret_5d": c[-1] / c[-6] - 1,
        "ret_21d": c[-1] / c[-22] - 1,
        "ret_63d": c[-1] / c[-64] - 1,
        "vol_21d": logret21.std(ddof=1) * np.sqrt(252),
        "drawdown_63d": (last63 / np.maximum.accumulate(last63) - 1).min(),
        "from_high_63d": c[-1] / last63.max() - 1,
        "volume_change": v[-5:].mean() / v[-68:-5].mean() - 1,
    }


def commodity_ret(comm: pd.DataFrame, col: str, d_now: str, d_then: str) -> float:
    s = comm[["date", col]].dropna()
    now, then = s[s["date"] <= d_now], s[s["date"] <= d_then]
    return now[col].iloc[-1] / then[col].iloc[-1] - 1


def build(decision_date: str, prices: pd.DataFrame, comm: pd.DataFrame, groups: dict[str, str]) -> pd.DataFrame:
    print(f"\n=== decision date {decision_date} ({ROUNDS[decision_date][0]}) ===")
    p = prices[prices["date"] <= decision_date]
    print(f"[prices] kept {len(p)} of {len(prices)} rows dated <= {decision_date} (leak guard)")
    assert p["date"].max() == decision_date, f"{decision_date} is not a trading day in prices.csv"

    cal = sorted(p.loc[p["ticker"] == BENCHMARK, "date"].unique())
    d_comm = cal[-1 - COMMODITY_LAG]
    d_comm_then = cal[-1 - COMMODITY_LAG - 21]
    c = comm[comm["date"] <= d_comm]
    print(f"[commodities] kept {len(c)} of {len(comm)} rows dated <= {d_comm} ({COMMODITY_LAG} trading days before t)")

    rows = []
    for t, g in p.groupby("ticker", sort=True):
        g = g.sort_values("date")
        if len(g) < N_HIST or g[["close", "volume"]].tail(N_HIST).isna().any().any():
            print(f"[prices] dropped {t}: fewer than {N_HIST} complete rows before {decision_date}")
            continue
        rows.append({"ticker": t, **stock_features(g)})
    feats = pd.DataFrame(rows)
    spy = feats.loc[feats["ticker"] == BENCHMARK, "ret_21d"].iloc[0]
    snap = feats[feats["ticker"] != BENCHMARK].copy()
    print(f"[snapshot] {len(feats)} tickers with features -> dropped {BENCHMARK} row -> {len(snap)} stocks")
    missing = sorted(set(groups) - set(snap["ticker"]))
    assert not missing, f"stocks missing from snapshot: {missing}"
    snap.insert(1, "group", snap["ticker"].map(groups))
    snap["spy_ret_21d"] = spy
    snap["oil_ret_21d"] = commodity_ret(c, "DCOILWTICO", d_comm, d_comm_then)
    snap["gas_ret_21d"] = commodity_ret(c, "DHHNGSP", d_comm, d_comm_then)
    num = snap.columns.drop(["ticker", "group"])
    assert snap[num].notna().all().all(), "NaN in snapshot"
    snap[num] = snap[num].round(4)

    latest = max(p["date"].max(), c["date"].max())
    assert latest <= decision_date
    print(f"[leak check] latest date used: prices {p['date'].max()}, commodities {c['date'].max()} "
          f"(<= {decision_date} OK)")
    return snap


def main(dates: list[str]) -> None:
    unknown = [d for d in dates if d not in ROUNDS]
    if unknown:
        sys.exit(f"ERROR: not a round in plan.md: {unknown}")
    cache = {}

    def sources(d):
        names = SNAPSHOT_SOURCES.get(d, ("prices.csv", "commodities.csv"))
        if names not in cache:
            p = pd.read_csv(RAW_DIR / names[0])
            c = pd.read_csv(RAW_DIR / names[1])
            print(f"read {names[0]} {len(p)} rows, {names[1]} {len(c)} rows")
            cache[names] = (p, c)
        return cache[names]
    groups = stock_groups()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for d in dates:
        out = OUT_DIR / f"{d}.csv"
        if out.exists():
            print(f"\n{out} already exists; skipped (snapshots are write-once)")
            continue
        prices, comm = sources(d)
        snap = build(d, prices, comm, groups)
        with out.open("x") as f:
            snap.to_csv(f, index=False, lineterminator="\n")
        out.chmod(0o444)
        print(f"saved {out}: {len(snap)} rows x {snap.shape[1]} columns")


if __name__ == "__main__":
    main(sys.argv[1:] or sorted(ROUNDS))
