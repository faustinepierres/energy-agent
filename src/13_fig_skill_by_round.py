"""13_fig_skill_by_round.py — selection skill per round, before vs after the cutoff (plan.md "## Score").

Usage: OUTCOMES_DIR=data/derived/outcomes_agent uv run python src/13_fig_skill_by_round.py

Left panel: each persona's selection skill in each of the 8 historical rounds and the anonymised Live 1 and Live 2
rounds, in time order, with the 4-round period means as short horizontal bars. Right panel: the period means
(before, after 4 rounds, after without 2026-06-30) with the permutation p-value from results/agent/allocation_scores.md.
Skill is recomputed here from the saved outcome files (OUTCOMES_DIR) and the committed replies using 09's scores();
the period means are checked against the table in results/agent/allocation_scores.md before plotting.
Writes results/agent/fig13_skill_by_round.png only. No causal claim: a figure of 4 + 4 rounds.
"""

import importlib.util
import json
import os
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from energy_agent.rounds import LIVE_DATES, PERSONAS, ROUNDS, ratings_dir  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUTCOMES = Path(os.environ.get("OUTCOMES_DIR", ROOT / "data" / "derived" / "outcomes_agent"))
TABLE = ROOT / "results" / "agent" / "allocation_scores.md"
OUT = ROOT / "results" / "agent" / "fig13_skill_by_round.png"
spec = importlib.util.spec_from_file_location("score09", ROOT / "src" / "09_score_allocations.py")
s09 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s09)

COLOR = {"risk-averse": "#2a78d6", "neutral": "#eb6834", "risk-lover": "#1baf7a"}  # categorical slots 1-3
MARKER = {"risk-averse": "o", "neutral": "s", "risk-lover": "^"}               # secondary encoding
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def period_table() -> pd.DataFrame:
    rows = []
    for line in TABLE.read_text().splitlines():
        m = re.match(r"\| (before cutoff|after cutoff)[^|]*\| (\d) \| ([\w-]+) \| ([+-][\d.]+)% \| ([\d.]+) \|", line)
        if m:
            name = line.split("|")[1].strip()
            rows.append({"period": name, "n": int(m.group(2)), "persona": m.group(3),
                         "mean": float(m.group(4)) / 100, "p": float(m.group(5))})
    t = pd.DataFrame(rows)
    print(f"read {len(t)} period rows from {TABLE.relative_to(ROOT)}")
    return t


def main() -> None:
    rids = list(ROUNDS)  # 8 historical + Live 1 + Live 2, anonymised arm only (named arms are in fig 15)
    sk = {}
    for r in rids:
        df = pd.read_csv(OUTCOMES / f"{r}.csv").set_index("ticker")
        cash = {p: json.loads((ratings_dir() / r / f"{p}.reply.json").read_text())["parsed"]["cash"] for p in PERSONAS}
        sk[r] = {p: s09.scores(df, cash)[p]["skill"] for p in PERSONAS}
    print(f"skill computed for {len(sk)} rounds from {OUTCOMES.relative_to(ROOT)} (anonymised arm; named arms left out)")
    pt = period_table()
    before = [r for r in rids if ROUNDS[r][0] == "before cutoff"]
    after = [r for r in rids if ROUNDS[r][0] == "after cutoff"]
    for p in PERSONAS:  # check recomputed means against the results table (rounded to 0.01 percentage points)
        for name, rr in [("before cutoff (4 rounds)", before), ("after cutoff (4 rounds)", after)]:
            m = np.mean([sk[r][p] for r in rr])
            ref = pt[(pt.period == name) & (pt.persona == p)]["mean"].item()
            if abs(m - ref) > 0.00006:
                sys.exit(f"ERROR: {p} {name}: recomputed {m:+.4%} vs table {ref:+.4%}")
    print("recomputed period means match results/agent/allocation_scores.md")

    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(12, 5.2), gridspec_kw={"width_ratios": [2.3, 1]})
    # x positions: gap between before / after / live blocks
    xs = {r: i for i, r in enumerate(before)}
    xs.update({r: 5 + i for i, r in enumerate(after)})
    xs.update({d: 10 + i for i, d in enumerate(LIVE_DATES)})
    off = {"risk-averse": -0.18, "neutral": 0.0, "risk-lover": 0.18}
    for p in PERSONAS:
        ax.scatter([xs[r] + off[p] for r in rids], [sk[r][p] * 100 for r in rids], s=46, marker=MARKER[p],
                   color=COLOR[p], edgecolor="white", linewidth=1.2, zorder=3, label=p)
        for rr, lo, hi in [(before, -0.4, 3.4), (after, 4.6, 8.4)]:
            m = np.mean([sk[r][p] for r in rr]) * 100
            ax.hlines(m, lo, hi, color=COLOR[p], linewidth=2, alpha=0.55, zorder=2)
    ax.axhline(0, color=MUTED, linewidth=1)
    for x in (4, 9):
        ax.axvline(x, color=GRID, linewidth=1)
    labels = {"2026-11-20": "Live 1\n(1 week)", "2026-11-27": "Live 2\n(1 week)"}
    ax.set_xticks([xs[r] for r in rids], [labels.get(r, r[:7]) for r in rids], fontsize=8, rotation=0)
    ax.set_xlim(-0.7, 11.7)
    ymax = max(abs(v) for d in sk.values() for v in d.values()) * 100 + 2
    ax.set_ylim(-ymax, ymax)
    for x, t in [(1.5, "before cutoff (2025)"), (6.5, "after cutoff (2026)"), (10.5, "live")]:
        ax.text(x, ymax - 1, t, ha="center", va="top", fontsize=9, color=MUTED)
    ax.set_ylabel("selection skill (percentage points vs equal-weighted list)")
    ax.set_title("Selection skill per round (decision month shown); bars = 4-round period mean", fontsize=10,
                 loc="left", color=INK)
    ax.legend(frameon=False, fontsize=9, loc="lower left")

    periods = ["before cutoff (4 rounds)", "after cutoff (4 rounds)", "after cutoff without 2026-06-30 (3 rounds)"]
    short = ["before\n(4)", "after\n(4)", "after w/o\n2026-06-30 (3)"]
    for j, name in enumerate(periods):
        for p in PERSONAS:
            row = pt[(pt.period == name) & (pt.persona == p)].iloc[0]
            x = j + off[p] * 1.4
            ax2.scatter(x, row["mean"] * 100, s=60, marker=MARKER[p], color=COLOR[p], edgecolor="white",
                        linewidth=1.2, zorder=3)
            ax2.text(x, row["mean"] * 100 + (0.45 if row["mean"] >= 0 else -0.45), f"p={row['p']:.3f}",
                     ha="center", va="bottom" if row["mean"] >= 0 else "top", fontsize=7, color=MUTED, rotation=90)
    ax2.axhline(0, color=MUTED, linewidth=1)
    ax2.set_xticks(range(3), short, fontsize=8)
    ax2.set_xlim(-0.6, 2.6)
    ax2.set_ylim(-6, 8)
    ax2.set_title("Period mean, one-sided permutation p\n(not corrected for 9 tests)", fontsize=10, loc="left",
                  color=INK)
    for a in (ax, ax2):
        a.grid(axis="y", color=GRID, linewidth=0.8)
        a.set_axisbelow(True)
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
        a.tick_params(colors=MUTED)
    fig.text(0.01, 0.01, "Source: src/13_fig_skill_by_round.py from data/derived/outcomes_agent/ and committed replies; "
             "p-values from results/agent/allocation_scores.md (09). Live rounds are 1 week and outside both periods.",
             fontsize=7, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=150)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
