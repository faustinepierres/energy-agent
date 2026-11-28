"""Shared rules for a rating round: anonymisation, message text, reply validation, leak patterns."""

import hashlib
import io
import json
import os
import random
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PERSONAS = ["risk-averse", "neutral", "risk-lover"]
AGENTS_DIR = ROOT / ".claude" / "agents"
BUDGET = 100_000
FORBIDDEN_COLUMN_TOKENS = {"open", "close", "price"}  # AGENTS.md: no price levels in snapshots


# plan.md "## Rounds": decision date -> (test, entry date, exit date)
ROUNDS = {
    "2024-12-31": ("before cutoff", "2025-01-02", "2025-01-31"),
    "2025-01-31": ("before cutoff", "2025-02-03", "2025-02-28"),
    "2025-02-28": ("before cutoff", "2025-03-03", "2025-03-31"),
    "2025-03-31": ("before cutoff", "2025-04-01", "2025-04-30"),
    "2026-06-30": ("after cutoff", "2026-07-01", "2026-07-31"),
    "2026-07-31": ("after cutoff", "2026-08-03", "2026-08-31"),
    "2026-08-31": ("after cutoff", "2026-09-01", "2026-09-30"),
    "2026-09-30": ("after cutoff", "2026-10-01", "2026-10-30"),
    "2026-11-20": ("live", "2026-11-23", "2026-11-27"),
    "2026-11-27": ("live", "2026-11-30", "2026-12-04"),  # Live 2, with feedback (plan.md)
}
ROUND_LABEL_SEED = 20261121
LIVE_DATE = "2026-11-20"   # Live 1
LIVE2_DATE = "2026-11-27"  # Live 2 (with feedback)
LIVE_DATES = (LIVE_DATE, LIVE2_DATE)
FEEDBACK_FROM = {LIVE2_DATE: LIVE_DATE}  # Live 2 messages carry feedback on the agent's own Live 1 result
NAMED_ARM = "live-named"  # plan.md: extra arm for the live rounds only (real tickers + group column)


def round_id(decision_date: str, arm: str = "anonymised") -> str:
    """Folder name under data/derived/ratings/: the decision date, plus '_live-named' for the named arm."""
    if arm == "anonymised":
        return decision_date
    if arm == NAMED_ARM and decision_date in LIVE_DATES:
        return f"{decision_date}_{NAMED_ARM}"
    raise ValueError(f"arm {arm!r} is not allowed for {decision_date} (live-named is for {', '.join(LIVE_DATES)} only)")


def named_view(snapshot: pd.DataFrame) -> pd.DataFrame:
    """Live-named arm: real tickers and group kept, sorted by ticker."""
    return snapshot.sort_values("ticker").reset_index(drop=True)


def round_number(decision_date: str) -> int:
    """'Round N' label: seeded random order of 1..9 over the nine original rounds; Live 2 is Round 10 (plan.md)."""
    if decision_date == LIVE2_DATE:
        return 10
    original = sorted(d for d in ROUNDS if d != LIVE2_DATE)
    labels = list(range(1, len(original) + 1))
    random.Random(ROUND_LABEL_SEED).shuffle(labels)
    return dict(zip(original, labels))[decision_date]


def stock_groups() -> dict[str, str]:
    """{ticker: group} from the '## Stock list' section of plan.md."""
    m = re.search(r"^## Stock list\s*$(.*?)(?=^## |\Z)", (ROOT / "plan.md").read_text(), flags=re.M | re.S)
    out = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(("Rule:", "Market-cap source")):
            g, ts = line.split(":", 1)
            out.update({t.strip(): g.strip() for t in ts.split(",")})
    return out


def ratings_dir() -> Path:
    return Path(os.environ.get("RATINGS_DIR", ROOT / "data" / "derived" / "ratings"))


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def round_seed(decision_date: str) -> int:
    """Fixed, reproducible seed per round: the decision date as an integer (2025-01-31 -> 20250131)."""
    return int(decision_date.replace("-", ""))


def make_key(tickers: list[str], decision_date: str) -> dict[str, str]:
    """code -> ticker. Codes A01..Ann, tickers in a seeded shuffle (new order each round)."""
    order = sorted(tickers)
    random.Random(round_seed(decision_date)).shuffle(order)
    return {f"A{i + 1:02d}": t for i, t in enumerate(order)}


def anonymise(snapshot: pd.DataFrame, key: dict[str, str]) -> pd.DataFrame:
    """Drop group, replace ticker by code, sort by code. Snapshot must have a 'ticker' column."""
    inv = {t: c for c, t in key.items()}
    out = snapshot.drop(columns=[c for c in snapshot.columns if c.lower() == "group"])
    out = out.assign(ticker=out["ticker"].map(inv)).rename(columns={"ticker": "code"})
    assert out["code"].notna().all(), "snapshot has a ticker missing from the key"
    return out.sort_values("code").reset_index(drop=True)


def snapshot_text(df: pd.DataFrame) -> str:
    buf = io.StringIO()
    df.to_csv(buf, index=False, lineterminator="\n")
    return buf.getvalue()


def build_message(round_number: int, shown_csv: str) -> str:
    """Round label + table only. The task and reply format live in the persona files."""
    return f"Round {round_number}\n\n{shown_csv}"


def parse_reply(raw: str) -> tuple[dict | None, list[str]]:
    """Parse the JSON reply; a single surrounding ```json fence is tolerated and noted."""
    notes = []
    s = raw.strip()
    m = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", s, flags=re.S)
    if m:
        s = m.group(1)
        notes.append("stripped a ``` code fence around the JSON")
    try:
        return json.loads(s), notes
    except json.JSONDecodeError as e:
        return None, notes + [f"invalid JSON: {e}"]


def _whole_dollars(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def validate_allocation(obj, codes: set[str]) -> list[str]:
    """Validate the persona reply format; return a list of errors (empty = valid).

    {"positions": {"<label>": {"usd": <int>, "reason": "<one line>"}, ...}, "cash": <int>}
    Whole dollars, no negatives, labels from the table, positions + cash == 100,000 exactly.
    """
    errs = []
    if not isinstance(obj, dict) or set(obj) != {"positions", "cash"}:
        return ["top level must be an object with exactly the keys 'positions' and 'cash'"]
    if not isinstance(obj["positions"], dict):
        return ["'positions' must be an object"]
    cash = obj["cash"]
    if not _whole_dollars(cash):
        errs.append(f"cash {cash!r} is not a whole-dollar integer")
        cash = 0
    elif cash < 0:
        errs.append(f"negative cash {cash}")
    unknown = set(obj["positions"]) - codes
    if unknown:
        errs.append(f"unknown labels: {sorted(unknown)}")
    total = cash
    for k, v in obj["positions"].items():
        if not isinstance(v, dict) or set(v) != {"usd", "reason"}:
            errs.append(f"{k}: must be an object with exactly 'usd' and 'reason'")
            continue
        if not _whole_dollars(v["usd"]):
            errs.append(f"{k}: usd {v['usd']!r} is not a whole-dollar integer")
            continue
        if v["usd"] < 0:
            errs.append(f"{k}: negative usd {v['usd']}")
        total += v["usd"]
        r = v["reason"]
        if not isinstance(r, str) or not r.strip() or "\n" in r.strip():
            errs.append(f"{k}: needs a one-line reason")
    if total != BUDGET:
        errs.append(f"amounts sum to {total}, not {BUDGET}")
    return errs


# --- leak patterns -------------------------------------------------------------------------------
_MONTHS = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?"
DATE_PATTERNS = {
    "ISO": r"(?<!\d)(?:19|20)\d{2}[-/.](?:0?[1-9]|1[0-2])[-/.](?:0?[1-9]|[12]\d|3[01])(?!\d)",
    "US/EU numeric": r"(?<!\d)(?:0?[1-9]|[12]\d|3[01])[-/.](?:0?[1-9]|[12]\d|3[01])[-/.](?:19|20)\d{2}(?!\d)",
    "month-name": rf"\b{_MONTHS}\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+(?:19|20)\d{{2}}\b"
                  rf"|\b\d{{1,2}}(?:st|nd|rd|th)?\s+{_MONTHS},?\s+(?:19|20)\d{{2}}\b"
                  rf"|\b{_MONTHS}\s+(?:19|20)\d{{2}}\b",
}
WARN_PATTERNS = {  # reported, not failing: may be false positives
    "bare year": r"(?<![\d.])(?:19|20)\d{2}(?![\d.])",
    "month name": rf"\b(?:January|February|March|April|June|July|August|September|October|November|December)\b",
    "quarter": r"\bQ[1-4]\b",
}


def find_patterns(text: str, patterns: dict[str, str]) -> dict[str, list[str]]:
    out = {}
    for name, pat in patterns.items():
        hits = re.findall(pat, text, flags=re.I if name == "month-name" else 0)
        if hits:
            out[name] = sorted(set(hits))
    return out


def forbidden_columns(columns) -> list[str]:
    bad = []
    for c in columns:
        tokens = set(re.split(r"[^a-z0-9]+", str(c).lower()))
        if tokens & FORBIDDEN_COLUMN_TOKENS or str(c).lower() == "group":
            bad.append(str(c))
    return bad


# --- recall check (plan.md "## Recall check") ------------------------------------------------------
RECALL_PERSONA = "recall"
RECALL_DATES = [d for d, (test, _, _) in ROUNDS.items() if test != "live"]  # 2025 and post-cutoff 2026 rounds


def build_recall_message(entry: str, exit_: str, tickers: list[str]) -> str:
    """Real holding-period dates and the 41 real tickers; no snapshot, no numbers."""
    return f"Start date: {entry}\nEnd date: {exit_}\n\nTickers ({len(tickers)}):\n" + "\n".join(sorted(tickers)) + "\n"


def validate_recall(obj, tickers: set[str]) -> list[str]:
    """{"answers": {"<TICKER>": {"half": "top"|"bottom", "confidence": 1|2|3}, ...}}, every ticker exactly once."""
    if not isinstance(obj, dict) or set(obj) != {"answers"} or not isinstance(obj["answers"], dict):
        return ["top level must be an object with exactly the key 'answers' (an object)"]
    errs = []
    ans = obj["answers"]
    missing, extra = sorted(tickers - set(ans)), sorted(set(ans) - tickers)
    if missing:
        errs.append(f"missing tickers: {missing}")
    if extra:
        errs.append(f"unknown tickers: {extra}")
    for t, v in ans.items():
        if not isinstance(v, dict) or set(v) != {"half", "confidence"}:
            errs.append(f"{t}: must be an object with exactly 'half' and 'confidence'")
            continue
        if v["half"] not in ("top", "bottom"):
            errs.append(f"{t}: half {v['half']!r} is not 'top' or 'bottom'")
        if not (isinstance(v["confidence"], int) and not isinstance(v["confidence"], bool) and v["confidence"] in (1, 2, 3)):
            errs.append(f"{t}: confidence {v['confidence']!r} is not 1, 2 or 3")
    return errs


def recall_truth(prices: pd.DataFrame, entry: str, exit_: str, tickers: list[str]) -> pd.DataFrame:
    """Return entry open -> exit close (adjusted); rank 1 = best; median stock 'excluded', 20 top, 20 bottom."""
    o = prices[(prices["date"] == entry) & prices["ticker"].isin(tickers)].set_index("ticker")["open"]
    c = prices[(prices["date"] == exit_) & prices["ticker"].isin(tickers)].set_index("ticker")["close"]
    assert len(o) == len(c) == len(tickers), f"missing prices on {entry} or {exit_}"
    r = (c / o - 1).rename("ret").to_frame()
    r["rank"] = r["ret"].rank(ascending=False, method="first").astype(int)
    n = len(r)
    median_rank = (n + 1) // 2 if n % 2 else None
    r["truth"] = ["excluded" if k == median_rank else ("top" if k <= n // 2 else "bottom") for k in r["rank"]]
    return r


def recall_reply(decision_date: str) -> dict | None:
    """The committed recall reply for a round, or None if missing/invalid."""
    f = ratings_dir() / f"{decision_date}_recall" / f"{RECALL_PERSONA}.reply.json"
    if not f.exists():
        return None
    rec = json.loads(f.read_text())
    return rec if rec["valid"] else None


EXCLUDED_RECALL = {"2026-08-31": "invalid reply: prose before the JSON block (plan.md, 'Excluded round')"}


def excluded_recall_answers(decision_date: str) -> dict:
    """Appendix only: the answers inside the fenced JSON block of an excluded (invalid) recall reply."""
    f = ratings_dir() / f"{decision_date}_recall" / f"{RECALL_PERSONA}.reply.json"
    rec = json.loads(f.read_text())
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", rec["raw_reply"], flags=re.S)
    obj = json.loads(m.group(1))
    errs = validate_recall(obj, set(stock_groups()))
    assert not errs, f"excluded reply's JSON block is not usable even for the appendix: {errs}"
    return obj["answers"]


# --- Live 2 feedback (plan.md "Live 2 (with feedback)") --------------------------------------------
def outcomes_dir() -> Path:
    return Path(os.environ.get("OUTCOMES_DIR", ROOT / "data" / "derived" / "outcomes"))


def is_committed(path: Path) -> bool:
    """True if the file is tracked by the git repo that holds it and unchanged since the last commit."""
    import subprocess
    git = ["git", "-C", str(path.parent)]
    tracked = subprocess.run(git + ["ls-files", "--error-unmatch", path.name], capture_output=True).returncode == 0
    clean = subprocess.run(git + ["diff", "--quiet", "HEAD", "--", path.name], capture_output=True).returncode == 0
    return tracked and clean


def build_feedback(prev_rid: str, persona: str, label_of: dict[str, str]) -> str:
    """The sub-agent's own result in the previous live round, labelled as in this round's table, no dates."""
    f = outcomes_dir() / f"{prev_rid}.csv"
    if not is_committed(f):
        raise RuntimeError(f"{f} must be committed before it is used as feedback")
    o = pd.read_csv(f)
    usd = o[f"usd_{persona}"]
    cash = BUDGET - int(usd.sum())
    port = float((usd / BUDGET * o["ret"]).sum())
    held = o[usd > 0].assign(label=lambda d: d["ticker"].map(label_of), usd=usd[usd > 0])
    assert held["label"].notna().all(), "a held stock has no label in this round"
    held = held.sort_values(["usd", "label"], ascending=[False, True])
    lines = ["Your previous round (one week, Monday open to Friday close):",
             f"Your portfolio: {port:+.2%}. Average of all {len(o)} stocks: {o['ret'].mean():+.2%}.",
             "Your holdings (labels as in this round's table):"]
    lines += [f"{r.label} ${int(r.usd):,} {r.ret:+.2%}" for r in held.itertuples()]
    lines.append(f"Cash ${cash:,} 0.00%")
    return "\n".join(lines) + "\n"


def build_message_with_feedback(round_number: int, shown_csv: str, feedback: str) -> str:
    return f"Round {round_number}\n\n{feedback}\n{shown_csv}"


def message_for(folder: Path, persona: str) -> str:
    """The exact message a persona gets: messages/<persona>.txt in feedback rounds, else the shared message.txt."""
    own = folder / "messages" / f"{persona}.txt"
    return own.read_text() if own.exists() else (folder / "message.txt").read_text()


# plan.md: data files per round. Snapshot sources (history up to t) and live outcome price files.
SNAPSHOT_SOURCES = {LIVE2_DATE: ("prices_2026-11-27.csv", "commodities_2026-11-27.csv")}  # others: prices.csv, commodities.csv
LIVE_PRICE_FILES = {LIVE_DATE: "prices_live.csv", LIVE2_DATE: "prices_live_2026-11-27.csv"}
