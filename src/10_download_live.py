"""10_download_live.py — prices for a live round's holding period (plan.md "Live prices", "Live 2").

Run once per live round, after its exit-day close has settled:
  uv run python src/10_download_live.py 2026-11-20   -> data/raw/prices_live.csv            (Live 1, done)
  uv run python src/10_download_live.py 2026-11-27   -> data/raw/prices_live_2026-11-27.csv (Live 2)
Downloads adjusted (auto_adjust=True) daily prices for the 41 stocks and SPY from the entry date to the
exit date into a NEW file (same columns as prices.csv). Nothing else in data/raw/ is touched. Refuses to
run before 21:30 UTC on the exit date or if the file already exists; drops anything dated after the exit date.
"""

import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yfinance as yf

from energy_agent.rounds import LIVE_DATE, LIVE_PRICE_FILES, ROUNDS, stock_groups

ROOT = Path(__file__).resolve().parent.parent


def main(decision_date: str) -> None:
    if decision_date not in LIVE_PRICE_FILES:
        sys.exit(f"ERROR: {decision_date} is not a live round ({list(LIVE_PRICE_FILES)})")
    _, START, LAST_DAY = ROUNDS[decision_date]
    END_EXCL = (pd.Timestamp(LAST_DAY) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    OUT = ROOT / "data" / "raw" / LIVE_PRICE_FILES[decision_date]
    y, m, d = map(int, LAST_DAY.split("-"))
    SETTLED_AFTER_UTC = datetime(y, m, d, 21, 30, tzinfo=timezone.utc)  # US close 21:00 UTC in winter; margin kept
    print(f"live round {decision_date}: {START} -> {LAST_DAY}, output {OUT.name}")
    now = datetime.now(timezone.utc)
    print(f"Run time (UTC): {now:%Y-%m-%d %H:%M:%S}, yfinance {yf.__version__}")
    if now < SETTLED_AFTER_UTC:
        sys.exit(f"ERROR: run after {SETTLED_AFTER_UTC:%Y-%m-%d %H:%M} UTC")
    if OUT.exists():
        sys.exit(f"ERROR: {OUT} already exists; data/raw/ is never overwritten")
    groups = stock_groups()
    tickers = list(groups) + ["SPY"]
    wide = yf.download(tickers, start=START, end=END_EXCL, auto_adjust=True, group_by="ticker",
                       progress=False, threads=False)
    frames = []
    for t in tickers:
        sub = wide[t][["Open", "Close", "Volume"]].reset_index()
        sub.columns = ["date", "open", "close", "volume"]
        sub.insert(1, "ticker", t)
        sub.insert(2, "group", groups.get(t, "benchmark"))
        frames.append(sub)
    df = pd.concat(frames, ignore_index=True)
    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
    print(f"[live] {len(df)} rows downloaded")
    na = df["close"].isna()
    df = df[~na]
    print(f"[live] dropped {na.sum()} rows with no close -> {len(df)} rows")
    late = df["date"] > LAST_DAY
    df = df[~late]
    print(f"[live] dropped {late.sum()} rows dated after {LAST_DAY} -> {len(df)} rows; latest date {df['date'].max()}")
    assert df["date"].max() <= LAST_DAY
    for t, g in df.groupby("ticker"):
        print(f"  {t:5s} {g['date'].min()} -> {g['date'].max()} ({len(g)} rows)")
    with OUT.open("x") as f:
        df.sort_values(["ticker", "date"]).to_csv(f, index=False)
    print(f"saved {OUT}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else LIVE_DATE)
