"""11_download_history_live2.py — full history up to the Live 2 decision date (plan.md "Live 2").

Run once:  uv run python src/11_download_history_live2.py
Same download, checks and coverage report as 01_download.py, but for 2024-07-01 .. 2026-11-27 inclusive,
into NEW files data/raw/prices_2026-11-27.csv and data/raw/commodities_2026-11-27.csv. Nothing else in
data/raw/ is touched; both files are refused if they already exist. Nothing dated after 2026-11-27 is kept.
"""

import importlib.util
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("download01", ROOT / "src" / "01_download.py")
d01 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d01)

d01.LAST_DAY = "2026-11-27"                     # inclusive (Live 2 decision date)
d01.END_EXCL = "2026-11-28"                     # yfinance end is exclusive
d01.PRICES_CSV = d01.RAW / "prices_2026-11-27.csv"
d01.COMMODITIES_CSV = d01.RAW / "commodities_2026-11-27.csv"
d01.SETTLED_AFTER_UTC = datetime(2026, 11, 27, 21, 30, tzinfo=timezone.utc)

if __name__ == "__main__":
    print(f"history for Live 2: {d01.START} .. {d01.LAST_DAY} -> {d01.PRICES_CSV.name}, {d01.COMMODITIES_CSV.name}")
    d01.main()
