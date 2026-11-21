"""Leak checks on what a sub-agent is shown. Each check returns (name, ok, detail)."""

import re

import pandas as pd

from energy_agent.rounds import DATE_PATTERNS, WARN_PATTERNS, find_patterns, forbidden_columns

Check = tuple[str, bool, str]


def static_checks(message: str, shown: pd.DataFrame, shown_csv: str, persona_texts: dict[str, str],
                  real_tickers: list[str], group_names: list[str], named: bool = False) -> tuple[list[Check], list[str]]:
    """Checks that need only the message, the shown snapshot and the persona files.

    named=True (live-named arm only): real tickers and the group column are allowed; dates and
    price-level columns are still forbidden.
    """
    checks: list[Check] = []
    warnings: list[str] = []

    checks.append(("snapshot shown verbatim in message", shown_csv in message, ""))

    bad_cols = [c for c in forbidden_columns(shown.columns) if not (named and c.lower() == "group")]
    label = "no open/close/price columns (group allowed: live-named arm)" if named else "no group/open/close/price columns"
    checks.append((label, not bad_cols, f"found: {bad_cols}" if bad_cols else ""))

    texts = {"message": message, **{f"persona {p}": t for p, t in persona_texts.items()}}
    for name, text in texts.items():
        dates = find_patterns(text, DATE_PATTERNS)
        checks.append((f"no dates in {name}", not dates, str(dates) if dates else ""))
        for w, hits in find_patterns(text, WARN_PATTERNS).items():
            warnings.append(f"{name}: {w} {hits[:10]}")

    if named:
        return checks, warnings
    tick = [t for t in real_tickers if re.search(rf"(?<![A-Za-z0-9]){re.escape(t)}(?![A-Za-z0-9])", message)]
    checks.append(("no real tickers in message (whole word, case-sensitive)", not tick, f"found: {tick}" if tick else ""))

    grp = [g for g in group_names if g.lower() in message.lower()]
    checks.append(("no group names in message", not grp, f"found: {grp}" if grp else ""))
    return checks, warnings


def print_checks(checks: list[Check], warnings: list[str]) -> bool:
    for name, ok, detail in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" -- {detail}" if detail else ""))
    for w in warnings:
        print(f"  [WARN] {w}")
    return all(ok for _, ok, _ in checks)
