"""10_download_live.py — prices for the live round's holding period (plan.md "Live prices").

Run once, after the 2026-11-27 close has settled:  uv run python src/10_download_live.py
Downloads adjusted (auto_adjust=True) daily prices for the 41 stocks and SPY, 2026-11-23 to 2026-11-27,
into the NEW file data/raw/prices_live.csv (same columns as prices.csv). Nothing else in data/raw/ is
touched. Refuses to run before 2026-11-27 21:30 UTC or if the file already exists; drops anything dated
after 2026-11-27.
"""

import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yfinance as yf

from energy_agent.rounds import stock_groups

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "raw" / "prices_live.csv"
START, LAST_DAY, END_EXCL = "2026-11-23", "2026-11-27", "2026-11-28"
SETTLED_AFTER_UTC = datetime(2026, 11, 27, 21, 30, tzinfo=timezone.utc)  # 2026-11-27 is a half day; margin kept


def main() -> None:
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
    main()
