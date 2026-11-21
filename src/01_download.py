"""01_download.py — download raw daily prices and FRED commodity series.

Writes (once; never overwrites):
  data/raw/prices.csv       date, ticker, group, open, close, volume  (adjusted, auto_adjust=True)
  data/raw/commodities.csv  date, DCOILWTICO, DHHNGSP                 (FRED, "." -> NaN)

Tickers and groups are read from the "## Stock list" section of plan.md; SPY is added as "benchmark".
Window: 2024-07-01 .. 2026-11-20 inclusive. Nothing dated after 2026-11-20 is kept.

Run: uv run python src/01_download.py
"""

import io
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / "plan.md"
RAW = ROOT / "data" / "raw"
PRICES_CSV = RAW / "prices.csv"
COMMODITIES_CSV = RAW / "commodities.csv"

START = "2024-07-01"
LAST_DAY = "2026-11-20"  # inclusive
END_EXCL = "2026-11-21"  # yfinance end is exclusive
BENCHMARK = "SPY"
FRED_SERIES = ["DCOILWTICO", "DHHNGSP"]
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"

# US close on 2026-11-20 is 16:00 EST = 21:00 UTC; allow 30 min to settle.
SETTLED_AFTER_UTC = datetime(2026, 11, 20, 21, 30, tzinfo=timezone.utc)


def read_stock_list(plan_path: Path) -> dict[str, str]:
    """Return {ticker: group} from the '## Stock list' section of plan.md."""
    text = plan_path.read_text()
    m = re.search(r"^## Stock list\s*$(.*?)(?=^## |\Z)", text, flags=re.M | re.S)
    if not m:
        sys.exit("ERROR: no '## Stock list' section in plan.md")
    groups: dict[str, str] = {}
    for line in m.group(1).splitlines():
        line = line.strip()
        if ":" not in line or line.startswith(("Rule:", "Market-cap source")):
            continue
        group, tickers = line.split(":", 1)
        for t in (t.strip() for t in tickers.split(",")):
            if not re.fullmatch(r"[A-Z.\-]+", t):
                sys.exit(f"ERROR: bad ticker {t!r} in line: {line}")
            if t in groups:
                sys.exit(f"ERROR: duplicate ticker {t} in plan.md")
            groups[t] = group.strip()
    if not groups:
        sys.exit("ERROR: '## Stock list' section has no tickers")
    counts = pd.Series(groups).value_counts(sort=False)
    print(f"Stock list from plan.md: {len(groups)} tickers in {len(counts)} groups")
    for g, n in counts.items():
        print(f"  {n:2d}  {g}")
    return groups


def check_guards() -> None:
    now = datetime.now(timezone.utc)
    print(f"Run time (UTC): {now:%Y-%m-%d %H:%M:%S}")
    if now < SETTLED_AFTER_UTC:
        sys.exit(
            f"ERROR: run before {SETTLED_AFTER_UTC:%Y-%m-%d %H:%M} UTC; the {LAST_DAY} bar "
            "would be intraday. Run again after the US close has settled."
        )
    for p in (PRICES_CSV, COMMODITIES_CSV):
        if p.exists():
            sys.exit(f"ERROR: {p.relative_to(ROOT)} already exists. data/raw/ is never overwritten; "
                     "delete it by hand if you really want to re-download.")


def drop_after_last_day(df: pd.DataFrame, name: str) -> pd.DataFrame:
    late = df["date"] > LAST_DAY
    df = df.loc[~late]
    print(f"[{name}] dropped {late.sum()} rows dated after {LAST_DAY} (leak guard) -> {len(df)} rows")
    max_date = df["date"].max()
    assert max_date <= LAST_DAY, f"{name}: max date {max_date} > {LAST_DAY}"
    print(f"[{name}] latest date kept: {max_date} (<= {LAST_DAY} OK)")
    return df


def download_prices(groups: dict[str, str]) -> pd.DataFrame:
    tickers = list(groups) + [BENCHMARK]
    print(f"\nDownloading {len(tickers)} tickers from Yahoo ({START} .. {END_EXCL} exclusive), auto_adjust=True")
    wide = yf.download(
        tickers, start=START, end=END_EXCL, auto_adjust=True,
        group_by="ticker", progress=False, threads=False,
    )
    frames = []
    for t in tickers:
        if t not in wide.columns.get_level_values(0):
            print(f"  WARNING: {t} missing from download")
            continue
        sub = wide[t][["Open", "Close", "Volume"]].reset_index()
        sub.columns = ["date", "open", "close", "volume"]
        sub.insert(1, "ticker", t)
        sub.insert(2, "group", groups.get(t, "benchmark"))
        frames.append(sub)
    df = pd.concat(frames, ignore_index=True)
    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
    print(f"[prices] reshaped wide -> long: {len(df)} rows ({len(frames)} tickers x {wide.shape[0]} dates)")

    na = df["close"].isna()
    df = df.loc[~na]
    print(f"[prices] dropped {na.sum()} rows with no close (date not traded by that ticker / padding) -> {len(df)} rows")

    df = drop_after_last_day(df, "prices")
    for col in ("open", "volume"):
        n = df[col].isna().sum()
        if n:
            print(f"[prices] note: {n} rows have missing {col} (kept)")
    return df.sort_values(["ticker", "date"]).reset_index(drop=True)


def download_fred() -> pd.DataFrame:
    print(f"\nDownloading FRED {', '.join(FRED_SERIES)} ({START} .. {LAST_DAY})")
    out = None
    for sid in FRED_SERIES:
        r = requests.get(FRED_URL, params={"id": sid, "cosd": START, "coed": LAST_DAY}, timeout=60)
        r.raise_for_status()
        s = pd.read_csv(io.StringIO(r.text), na_values=["."])
        s.columns = ["date", sid]
        s[sid] = pd.to_numeric(s[sid])  # raises if anything other than numbers / "." came back
        print(f"[{sid}] {len(s)} rows, {s[sid].isna().sum()} missing values ('.')")
        if out is None:
            out = s
        else:
            out = out.merge(s, on="date", how="outer")
            print(f"[commodities] outer merge on date with {sid} -> {len(out)} rows")
    out["date"] = pd.to_datetime(out["date"]).dt.strftime("%Y-%m-%d")
    out = drop_after_last_day(out, "commodities")
    return out.sort_values("date").reset_index(drop=True)


def coverage_report(prices: pd.DataFrame, comm: pd.DataFrame) -> None:
    print("\n=== Price coverage (missing days measured against SPY's trading calendar) ===")
    spy_dates = pd.Index(prices.loc[prices["ticker"] == BENCHMARK, "date"].unique()).sort_values()
    if spy_dates.empty:
        print("WARNING: no SPY rows; cannot check missing days")
    spy_last = spy_dates.max() if not spy_dates.empty else None
    print(f"{'ticker':7s} {'first':10s} {'last':10s} {'rows':>5s}  flags")
    flagged = 0
    for t, g in prices.groupby("ticker", sort=True):
        first, last, n = g["date"].min(), g["date"].max(), len(g)
        flags = []
        if first > START:
            flags.append("LATE_START")
        if spy_last is not None and last < spy_last:
            flags.append("ENDS_EARLY")
        expected = spy_dates[(spy_dates >= first) & (spy_dates <= last)]
        missing = expected.difference(pd.Index(g["date"]))
        if len(missing):
            ex = ", ".join(missing[:5])
            flags.append(f"MISSING_DAYS={len(missing)} (e.g. {ex})")
        flagged += bool(flags)
        print(f"{t:7s} {first} {last} {n:5d}  {' '.join(flags)}")
    print(f"{flagged} tickers flagged")

    print("\n=== Commodity coverage ===")
    for sid in FRED_SERIES:
        s = comm.dropna(subset=[sid])
        print(f"{sid:11s} first {s['date'].min()}  last {s['date'].max()}  "
              f"values {len(s)}  missing {comm[sid].isna().sum()}")


def main() -> None:
    print(f"yfinance {yf.__version__}, pandas {pd.__version__}")
    check_guards()
    groups = read_stock_list(PLAN)
    prices = download_prices(groups)
    comm = download_fred()

    # Write only after both downloads succeeded, so data/raw never holds a half set.
    RAW.mkdir(parents=True, exist_ok=True)
    prices.to_csv(PRICES_CSV, index=False)
    comm.to_csv(COMMODITIES_CSV, index=False)
    print(f"\nSaved {PRICES_CSV.relative_to(ROOT)}: {len(prices)} rows")
    print(f"Saved {COMMODITIES_CSV.relative_to(ROOT)}: {len(comm)} rows")

    coverage_report(prices, comm)


if __name__ == "__main__":
    main()
