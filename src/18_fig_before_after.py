"""18_fig_before_after.py — figure: mean selection skill before vs after the cutoff, with permutation p-values.

Usage: uv run python src/18_fig_before_after.py [SCORES_MD] [OUT_PNG]
Defaults: results/workflow/allocation_scores.md -> results/workflow/fig18_before_after.png (refused if it exists).

Every plotted number (period means and one-sided permutation p-values) is read from the "## Per period (mean over
rounds)" table of SCORES_MD (written by 09_score_allocations.py); nothing is recomputed. The p-values come from
plan.md's within-round permutation test (10,000 shuffles, seed 20261121). Rounds are treated as independent and the
personas often hold the same stocks, so the three personas are not independent of each other.
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results" / "workflow" / "allocation_scores.md"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "results" / "workflow" / "fig18_before_after.png"

PERSONAS = ["risk-averse", "neutral", "risk-lover"]
COLORS = {"risk-averse": "#2a78d6", "neutral": "#eb6834", "risk-lover": "#1baf7a"}  # same as figure 17
INK, INK2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
PERIODS = [("before cutoff (4 rounds)", "Before cutoff\n(4 rounds, 2025)"),
           ("after cutoff (4 rounds)", "After cutoff\n(4 rounds, 2026)"),
           ("after cutoff without 2026-06-30 (3 rounds)", "After cutoff\nwithout 2026-06-30 (3 rounds)")]


def read_table(md: Path, heading: str) -> pd.DataFrame:
    lines = md.read_text().splitlines()
    start = lines.index(heading)
    block = []
    for ln in lines[start + 1:]:
        if ln.startswith("|"):
            block.append(ln)
        elif block:
            break
    cells = [[c.strip() for c in ln.strip("|").split("|")] for ln in block]
    df = pd.DataFrame(cells[2:], columns=cells[0])
    print(f"read {heading!r}: {len(df)} rows")
    return df


def main() -> None:
    if OUT.exists():
        sys.exit(f"ERROR: {OUT} exists; not overwriting")
    df = read_table(SRC, "## Per period (mean over rounds)")
    assert len(df) == len(PERIODS) * len(PERSONAS), "expected 3 periods x 3 personas"
    df["skill"] = df["mean selection skill"].str.replace("%", "").astype(float) / 100
    df["p"] = df["permutation p"].astype(float)

    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=150)
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)
    offs = {"risk-averse": -0.22, "neutral": 0.0, "risk-lover": 0.22}
    for i, (key, _) in enumerate(PERIODS):
        for p in PERSONAS:
            row = df[(df["period"] == key) & (df["persona"] == p)].iloc[0]
            xx = i + offs[p]
            ax.plot([xx, xx], [0, row["skill"]], color=COLORS[p], linewidth=2, zorder=3, solid_capstyle="round")
            ax.scatter([xx], [row["skill"]], s=70, color=COLORS[p], edgecolor=SURFACE, linewidth=2, zorder=4,
                       label=p if i == 0 else None)
            dy = 0.004 if row["skill"] >= 0 else -0.004
            ax.text(xx, row["skill"] + dy, f"{row['skill']:+.1%}\np = {row['p']:.3f}", ha="center",
                    va="bottom" if dy > 0 else "top", fontsize=8,
                    color=INK if row["p"] < 0.05 else INK2, fontweight="bold" if row["p"] < 0.05 else "normal")
    ax.axhline(0, color=AXIS, linewidth=1, zorder=2)
    ax.set_xticks(range(len(PERIODS)), [lab for _, lab in PERIODS], fontsize=9, color=INK2)
    ax.set_xlim(-0.6, len(PERIODS) - 0.4)
    ax.set_ylim(-0.04, 0.065)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.tick_params(axis="y", colors=MUTED, labelsize=9, length=0)
    ax.tick_params(axis="x", length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.6, zorder=1)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_ylabel("Mean selection skill over the period's rounds", color=INK2, fontsize=9)
    ax.set_title("Mean selection skill before vs after the cutoff", loc="left", color=INK, fontsize=13, pad=36)
    ax.text(0, 1.02, "Source: results/workflow/allocation_scores.md (09_score_allocations.py).\np = one-sided "
            "within-round permutation test; bold = p < 0.05. 3-4 rounds per period: low power.",
            transform=ax.transAxes, color=MUTED, fontsize=8)
    leg = ax.legend(loc="lower right", frameon=False, fontsize=9, ncol=3)
    for t in leg.get_texts():
        t.set_color(INK2)
    fig.tight_layout()
    with OUT.open("xb") as f:
        fig.savefig(f, format="png", facecolor=SURFACE)
    print(f"wrote {OUT}: {len(PERIODS)} periods x {len(PERSONAS)} personas = {len(df)} points")


if __name__ == "__main__":
    main()
