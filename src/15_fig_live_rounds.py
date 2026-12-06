"""15_fig_live_rounds.py — Live 1 and Live 2, anonymised vs live-named arm (plan.md "## Rounds", "Live 2").

Usage: OUTCOMES_DIR=data/derived/outcomes_agent uv run python src/15_fig_live_rounds.py

Live rounds are one week, reported separately, and not part of either period (plan.md). For each live round and arm,
the figure shows each persona's selection skill (left) and total-portfolio excess, cash at 0% (right), recomputed
here with 09's scores() from the saved outcome files and committed replies, and checked against the per-round table
in results/agent/allocation_scores.md. The benchmark (equal-weighted return of the 41 stocks) is written under each
group. One week per round, no control arm for the feedback in Live 2: no causal reading of Live 1 -> Live 2.
Writes results/agent/fig15_live_rounds.png only.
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
import pandas as pd  # noqa: E402

from energy_agent.rounds import LIVE_DATES, NAMED_ARM, PERSONAS, ratings_dir, round_id  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUTCOMES = Path(os.environ.get("OUTCOMES_DIR", ROOT / "data" / "derived" / "outcomes_agent"))
TABLE = ROOT / "results" / "agent" / "allocation_scores.md"
OUT = ROOT / "results" / "agent" / "fig15_live_rounds.png"
spec = importlib.util.spec_from_file_location("score09", ROOT / "src" / "09_score_allocations.py")
s09 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s09)

COLOR = {"risk-averse": "#2a78d6", "neutral": "#eb6834", "risk-lover": "#1baf7a"}
MARKER = {"risk-averse": "o", "neutral": "s", "risk-lover": "^"}
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def main() -> None:
    groups = [(d, arm) for d in LIVE_DATES for arm in ("anonymised", NAMED_ARM)]
    table = {line.split("|")[1].strip(): [c.strip() for c in line.split("|")[2:-1]]
             for line in TABLE.read_text().splitlines() if re.match(r"\| 2026-11-(20|27)", line)}
    vals = {}
    for d, arm in groups:
        rid = round_id(d, arm)
        df = pd.read_csv(OUTCOMES / f"{rid}.csv").set_index("ticker")
        cash = {p: json.loads((ratings_dir() / rid / f"{p}.reply.json").read_text())["parsed"]["cash"] for p in PERSONAS}
        sc = s09.scores(df, cash)
        vals[rid] = (float(df["ret"].mean()), sc, cash)
        ref = table[rid]  # test, benchmark, then skill/total per persona
        got = [f"{df['ret'].mean():+.2%}"] + [f"{sc[p][k]:+.2%}" for p in PERSONAS for k in ("skill", "total")]
        if got != ref[1:]:
            sys.exit(f"ERROR: {rid} recomputed {got} vs table {ref[1:]}")
    print(f"recomputed {len(vals)} live round/arm rows; they match {TABLE.relative_to(ROOT)}")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)
    xpos = [0, 1, 2.6, 3.6]
    off = {"risk-averse": -0.2, "neutral": 0.0, "risk-lover": 0.2}
    for ax, key, title in [(axes[0], "skill", "Selection skill (invested money vs list mean)"),
                           (axes[1], "total", "Total-portfolio excess ($100,000, cash at 0%)")]:
        for p in PERSONAS:
            ys = [vals[round_id(d, a)][1][p][key] * 100 for d, a in groups]
            ax.scatter([x + off[p] for x in xpos], ys, s=60, marker=MARKER[p], color=COLOR[p], edgecolor="white",
                       linewidth=1.2, zorder=3, label=p)
        ax.axhline(0, color=MUTED, linewidth=1)
        ax.axvline(1.8, color=GRID, linewidth=1)
        ax.set_xticks(xpos, [f"{'anonymised' if a == 'anonymised' else 'named'}\nbench "
                             f"{vals[round_id(d, a)][0]:+.2%}" for d, a in groups], fontsize=8)
        ax.text(0.5, 3.4, "Live 1 (2026-11-23 → 11-27)", ha="center", fontsize=9, color=MUTED)
        ax.text(3.1, 3.4, "Live 2, with feedback\n(2026-11-30 → 12-04)", ha="center", fontsize=9, color=MUTED)
        ax.set_ylim(-3, 4)
        ax.set_xlim(-0.5, 4.1)
        ax.set_title(title, fontsize=10, loc="left", color=INK)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.tick_params(colors=MUTED)
    axes[0].set_ylabel("percentage points vs equal-weighted 41-stock return")
    axes[0].legend(frameon=False, fontsize=8, loc="lower left")
    fig.text(0.01, 0.01, "Source: src/15_fig_live_rounds.py from data/derived/outcomes_agent/ and committed replies "
             "(09 scores()). One week each; outside the before/after periods; feedback has no control arm.",
             fontsize=7, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT, dpi=150)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
