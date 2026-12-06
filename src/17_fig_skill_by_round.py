"""17_fig_skill_by_round.py — figure: selection skill per round for the three personas.

Usage: uv run python src/17_fig_skill_by_round.py [SCORES_MD] [OUT_PNG]
Defaults: results/workflow/allocation_scores.md -> results/workflow/fig17_skill_by_round.png (refused if it exists).

Every plotted number is read from the "## Per round" table of SCORES_MD (written by 09_score_allocations.py);
nothing is recomputed. Rounds are shown in time order: 4 before the cutoff, 4 after, then Live 1 and Live 2
(anonymised arms only; the live-named arms are left out, as plan.md reports them separately).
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
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "results" / "workflow" / "fig17_skill_by_round.png"

PERSONAS = ["risk-averse", "neutral", "risk-lover"]
COLORS = {"risk-averse": "#2a78d6", "neutral": "#eb6834", "risk-lover": "#1baf7a"}  # dataviz default slots 1-3
INK, INK2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"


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


def pct(s: str) -> float:
    return float(s.replace("%", "")) / 100


def main() -> None:
    if OUT.exists():
        sys.exit(f"ERROR: {OUT} exists; not overwriting")
    df = read_table(SRC, "## Per round")
    keep = df[~df["round"].str.contains("live-named")].copy()
    print(f"dropped {len(df) - len(keep)} live-named rows (reported separately in plan.md) -> {len(keep)} rounds")
    keep = keep.sort_values("round").reset_index(drop=True)  # ISO dates sort in time order
    labels = []
    for r, t in zip(keep["round"], keep["test"]):
        tag = {"before cutoff": "", "after cutoff": ""}.get(t, "\nLive 1" if r == "2026-11-20" else "\nLive 2")
        labels.append(r[:7] + tag)

    fig, ax = plt.subplots(figsize=(11, 5.2), dpi=150)
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)
    x = np.arange(len(keep))
    w = 0.26
    # period bands: before and live shaded, after left plain, with a divider line at each boundary
    live = keep.index[keep["test"].str.startswith("live")]
    spans = [("Before cutoff (2025)", keep.index[keep["test"] == "before cutoff"], True),
             ("After cutoff (2026)", keep.index[keep["test"] == "after cutoff"], False),
             ("Live (1 week)", live, True)]
    for name, idx, shade in spans:
        if shade:
            ax.axvspan(idx.min() - 0.5, idx.max() + 0.5, color="#f2f1ec", zorder=0)
        ax.text((idx.min() + idx.max()) / 2, 0.235, name, ha="center", va="top", color=INK2, fontsize=10)
    for _, idx, _ in spans[1:]:
        ax.axvline(idx.min() - 0.5, color=AXIS, linewidth=0.8, linestyle=(0, (3, 3)), zorder=1)
    for k, p in enumerate(PERSONAS):
        vals = keep[f"{p} skill"].map(pct).to_numpy()
        ax.bar(x + (k - 1) * w, vals, width=w - 0.02, color=COLORS[p], label=p, zorder=3,
               edgecolor=SURFACE, linewidth=1)
    ax.axhline(0, color=AXIS, linewidth=1, zorder=2)
    ax.set_xticks(x, labels, fontsize=9, color=INK2)
    ax.set_ylim(-0.12, 0.24)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.tick_params(axis="y", colors=MUTED, labelsize=9, length=0)
    ax.tick_params(axis="x", length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.6, zorder=1)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_ylabel("Selection skill (invested-weighted excess\nover the equal-weighted 41 stocks)", color=INK2,
                  fontsize=9)
    ax.set_title("Selection skill per round, by persona", loc="left", color=INK, fontsize=13, pad=26)
    ax.text(0, 1.02, "Source: results/workflow/allocation_scores.md (09_score_allocations.py). Anonymised arms only; "
            "live rounds are one week, historical rounds one month.", transform=ax.transAxes, color=MUTED, fontsize=8)
    leg = ax.legend(loc="upper right", bbox_to_anchor=(1.0, 0.88), frameon=False, fontsize=9, ncol=1)
    for t in leg.get_texts():
        t.set_color(INK2)
    fig.tight_layout()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("xb") as f:
        fig.savefig(f, format="png", facecolor=SURFACE)
    print(f"wrote {OUT}: {len(keep)} rounds x {len(PERSONAS)} personas = {len(keep) * len(PERSONAS)} bars")


if __name__ == "__main__":
    main()
