"""08_recall_rules.py — does the recall model just follow a simple rule? (plan.md "Rule check")

Usage: uv run python src/08_recall_rules.py

Rules, fixed in plan.md before anything was computed, each label every stock top/bottom using only data
on or before the decision date t (the round's snapshot):
  R1 group rule: top = Nuclear and fuel, Renewables and storage, Power, grid and cooling equipment (18 stocks)
  R2 momentum:   top = ranks 1-20 by ret_63d
  R3 volatility: top = ranks 1-20 by vol_21d (highest first)
Ties broken alphabetically. Measured on the same 40 scored stocks as the recall truth (median left out):
rule accuracy vs truth, model-rule agreement, model accuracy where the rule is wrong (k of n).
Rounds are the unit. Uses only committed, valid recall replies. Writes results/recall_rules.md.
Env overrides for dry runs: RATINGS_DIR, RECALL_PRICES (fake prices), RULES_OUT.
"""

import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

from energy_agent.rounds import (EXCLUDED_RECALL, excluded_recall_answers, RECALL_DATES, RECALL_PERSONA, ROUNDS, ratings_dir, recall_reply, recall_truth,
                                 stock_groups)

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get("RULES_OUT", ROOT / "results" / "recall_rules.md"))
R1_TOP_GROUPS = ["Nuclear and fuel", "Renewables and storage", "Power, grid and cooling equipment"]
PERIOD = {"before cutoff": "2025 (before cutoff)", "after cutoff": "2026 (after cutoff)"}


def committed(path: Path) -> bool:
    git = ["git", "-C", str(path.parent)]
    tracked = subprocess.run(git + ["ls-files", "--error-unmatch", path.name], capture_output=True).returncode == 0
    clean = subprocess.run(git + ["diff", "--quiet", "HEAD", "--", path.name], capture_output=True).returncode == 0
    return tracked and clean


def rank_rule(snap: pd.DataFrame, col: str) -> pd.Series:
    """top = ranks 1-20 by col (highest first), ties broken alphabetically by ticker."""
    order = snap.sort_values([col, "ticker"], ascending=[False, True])["ticker"].tolist()
    return pd.Series({t: ("top" if i < 20 else "bottom") for i, t in enumerate(order)})


def rules_for(d: str, groups: dict[str, str]) -> pd.DataFrame:
    snap = pd.read_csv(ROOT / "data" / "derived" / "snapshots" / f"{d}.csv")  # data dated <= t only (03_snapshots.py)
    r1 = pd.Series({t: ("top" if g in R1_TOP_GROUPS else "bottom") for t, g in groups.items()})
    assert (r1 == "top").sum() == 18, "R1 should mark 18 stocks top"
    return pd.DataFrame({"R1": r1, "R2": rank_rule(snap, "ret_63d"), "R3": rank_rule(snap, "vol_21d")})


def frac(k: int, n: int) -> str:
    return "n/a" if n == 0 else f"{k}/{n} = {k / n:.1%}"


def main() -> None:
    prices = pd.read_csv(os.environ.get("RECALL_PRICES", ROOT / "data" / "raw" / "prices.csv"))
    groups = stock_groups()
    rows = []
    for d in RECALL_DATES:
        f = ratings_dir() / f"{d}_recall" / f"{RECALL_PERSONA}.reply.json"
        rec = recall_reply(d)
        if rec is None:
            print(f"[{d}] no valid recall reply; skipped")
            continue
        if not committed(f):
            sys.exit(f"ERROR: {f} is not committed (or changed since).")
        test, entry, exit_ = ROUNDS[d]
        model = pd.DataFrame(rec["parsed"]["answers"]).T["half"]
        df = recall_truth(prices, entry, exit_, sorted(model.index)).join(model).join(rules_for(d, groups))
        s = df[df["truth"] != "excluded"]
        print(f"[{d}] {len(df)} stocks -> median left out -> {len(s)} scored")
        for rule in ["R1", "R2", "R3"]:
            wrong = s[s[rule] != s["truth"]]
            rows.append({"round": d, "period": PERIOD[test], "rule": rule,
                         "rule_k": int((s[rule] == s["truth"]).sum()), "n": len(s),
                         "agree_k": int((s["half"] == s[rule]).sum()),
                         "model_k": int((s["half"] == s["truth"]).sum()),
                         "wrong_k": int((wrong["half"] == wrong["truth"]).sum()), "wrong_n": len(wrong)})
    if not rows:
        sys.exit("no valid, committed recall replies")
    t = pd.DataFrame(rows)
    nb = t[t["period"].str.startswith("2025")]["round"].nunique()
    na = t[~t["period"].str.startswith("2025")]["round"].nunique()
    lines = ["# Recall check: does the model just follow a rule?", "",
             "Made by `src/08_recall_rules.py`. Rules fixed in plan.md before computing: **R1** group rule (top = "
             "Nuclear and fuel, Renewables and storage, Power, grid and cooling equipment; 18 stocks), **R2** top 20 by "
             "63-day return before the period, **R3** top 20 by 21-day volatility before the period. All measured on "
             "the 40 scored stocks per round (median left out). If the model only follows a rule, its accuracy where "
             "that rule is wrong is near 0%; if it remembers outcomes, it stays high.", "",
             f"**Unit of analysis: rounds.** Only {nb} rounds before the cutoff and {na} after (2026-08-31 excluded as "
             "invalid): too few independent observations for a reliable test. No p-values are shown. Every 2026 "
             "answer was confidence 1.", ""]
    for rule in ["R1", "R2", "R3"]:
        g = t[t["rule"] == rule]
        lines += [f"## {rule}", "", "| round | period | model accuracy | rule accuracy | model–rule agreement | "
                  "model accuracy where rule is wrong |", "|---|---|---|---|---|---|"]
        lines += [f"| {r.round} | {r.period} | {frac(r.model_k, r.n)} | {frac(r.rule_k, r.n)} | {frac(r.agree_k, r.n)} | "
                  f"{frac(r.wrong_k, r.wrong_n)} |" for r in g.itertuples()]
        lines.append("")
    lines += ["## Per period (mean of per-round values)", "",
              "| rule | period | rounds | model accuracy | rule accuracy | model–rule agreement | model accuracy where rule is wrong |",
              "|---|---|---|---|---|---|---|"]
    for (rule, period), g in t.groupby(["rule", "period"], sort=False):
        w = [r.wrong_k / r.wrong_n for r in g.itertuples() if r.wrong_n]
        lines.append(f"| {rule} | {period} | {len(g)} | {(g.model_k / g.n).mean():.1%} | {(g.rule_k / g.n).mean():.1%} | "
                     f"{(g.agree_k / g.n).mean():.1%} | {(sum(w) / len(w)) if w else float('nan'):.1%} |")
    for d, why in EXCLUDED_RECALL.items():
        f = ratings_dir() / f"{d}_recall" / f"{RECALL_PERSONA}.reply.json"
        if not committed(f):
            sys.exit(f"ERROR: {f} is not committed (or changed since).")
        test, entry, exit_ = ROUNDS[d]
        model = pd.DataFrame(excluded_recall_answers(d)).T["half"]
        df = recall_truth(prices, entry, exit_, sorted(model.index)).join(model).join(rules_for(d, groups))
        s_ = df[df["truth"] != "excluded"]
        lines += ["", f"## Appendix: excluded round {d} ({why})", "", "Excluded from every headline number and per-period mean above. Why: the reply had prose before its JSON "
                  "block, which the validator (committed before any recall call) rejects; the user decided to exclude it "
                  "before any recall score had been computed (plan.md, 'Excluded round'). Reported here so the exclusion "
                  "can be checked. Answers read from the JSON block inside the reply.", "",
                  "| rule | model accuracy | rule accuracy | model–rule agreement | model accuracy where rule is wrong |",
                  "|---|---|---|---|---|"]
        for rule in ["R1", "R2", "R3"]:
            wrong = s_[s_[rule] != s_["truth"]]
            lines.append(f"| {rule} | {frac(int((s_['half'] == s_['truth']).sum()), len(s_))} | "
                         f"{frac(int((s_[rule] == s_['truth']).sum()), len(s_))} | {frac(int((s_['half'] == s_[rule]).sum()), len(s_))} | "
                         f"{frac(int((wrong['half'] == wrong['truth']).sum()), len(wrong))} |")
        print(f"[{d}] EXCLUDED round, appendix only")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
