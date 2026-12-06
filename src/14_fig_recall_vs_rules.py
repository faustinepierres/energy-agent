"""14_fig_recall_vs_rules.py — recall memory vs rule-following (plan.md "## Recall check", "Rule check").

Usage: uv run python src/14_fig_recall_vs_rules.py

Reads results/agent/recall_rules.md (made by src/08_recall_rules.py; it also holds model accuracy per round, which
equals results/agent/recall_accuracy.md). Two panels over the 7 valid recall rounds (2026-08-31 is excluded, as in
plan.md, and not drawn):
  left:  model accuracy and the accuracy of rules R1-R3 per round; 50% reference line.
  right: model accuracy on the stocks each rule gets wrong (k/n), per round. Near 0% = the model's answers
         are explained by that rule; staying high = the model knows something the rule does not.
Rounds are the unit (40 answers per round are not independent); no p-values are drawn.
Writes results/agent/fig14_recall_vs_rules.png only.
"""

import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "results" / "agent" / "recall_rules.md"
ACC = ROOT / "results" / "agent" / "recall_accuracy.md"
OUT = ROOT / "results" / "agent" / "fig14_recall_vs_rules.png"
RULE_COLOR = {"R1": "#2a78d6", "R2": "#eb6834", "R3": "#1baf7a"}  # categorical slots 1-3
RULE_MARK = {"R1": "s", "R2": "^", "R3": "D"}
RULE_NAME = {"R1": "R1 group rule", "R2": "R2 63-day momentum", "R3": "R3 21-day volatility"}
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"
FRAC = r"(\d+)/(\d+) = [\d.]+%"


def parse() -> pd.DataFrame:
    rows, rule = [], None
    for line in SRC.read_text().splitlines():
        if line.startswith("## Appendix"):
            break  # excluded round stays out (plan.md)
        m = re.match(r"## (R\d)$", line)
        if m:
            rule = m.group(1)
            continue
        m = re.match(rf"\| (\d{{4}}-\d\d-\d\d) \| ([^|]+) \| {FRAC} \| {FRAC} \| {FRAC} \| {FRAC} \|", line)
        if m and rule:
            g = [int(x) for x in m.groups()[2:]]
            rows.append({"round": m.group(1), "period": m.group(2).strip(), "rule": rule,
                         "model": g[0] / g[1], "rule_acc": g[2] / g[3], "agree": g[4] / g[5],
                         "wrong_k": g[6], "wrong_n": g[7]})
    t = pd.DataFrame(rows)
    print(f"read {len(t)} rule rows ({t['round'].nunique()} rounds x {t['rule'].nunique()} rules) from {SRC.relative_to(ROOT)}")
    # cross-check model accuracy against recall_accuracy.md
    acc = {m.group(1): int(m.group(2)) / int(m.group(3)) for m in
           re.finditer(rf"^\| (\d{{4}}-\d\d-\d\d) \| [^|]+ \| [^|]+ \| {FRAC} \|", ACC.read_text().split("## Per period")[0], re.M)}
    for r, g in t.groupby("round"):
        assert g["model"].nunique() == 1 and abs(g["model"].iloc[0] - acc[r]) < 1e-12, r
    print("model accuracy per round matches results/agent/recall_accuracy.md")
    return t


def main() -> None:
    t = parse()
    rounds = list(dict.fromkeys(t["round"]))
    before = [r for r in rounds if r.startswith("2024") or r.startswith("2025")]
    x = {r: i + (0.8 if r not in before else 0) for i, r in enumerate(rounds)}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
    off = {"R1": -0.2, "R2": 0.0, "R3": 0.2}
    model = t.drop_duplicates("round").set_index("round")["model"]
    a1.plot([x[r] for r in before], [model[r] * 100 for r in before], color=INK, linewidth=2, zorder=3)
    a1.plot([x[r] for r in rounds if r not in before], [model[r] * 100 for r in rounds if r not in before],
            color=INK, linewidth=2, zorder=3)
    a1.scatter([x[r] for r in rounds], [model[r] * 100 for r in rounds], s=70, color=INK, edgecolor="white",
               linewidth=1.5, zorder=4, label="recall model")
    for rule in RULE_COLOR:
        g = t[t.rule == rule].set_index("round")
        a1.scatter([x[r] + off[rule] for r in rounds], [g.loc[r, "rule_acc"] * 100 for r in rounds], s=40,
                   marker=RULE_MARK[rule], color=RULE_COLOR[rule], edgecolor="white", linewidth=1, zorder=3,
                   label=RULE_NAME[rule])
        a2.scatter([x[r] + off[rule] for r in rounds],
                   [g.loc[r, "wrong_k"] / g.loc[r, "wrong_n"] * 100 for r in rounds], s=46, marker=RULE_MARK[rule],
                   color=RULE_COLOR[rule], edgecolor="white", linewidth=1, zorder=3, label=RULE_NAME[rule])
        for r in rounds:
            a2.annotate(f"{g.loc[r, 'wrong_k']}/{g.loc[r, 'wrong_n']}", (x[r] + off[rule], g.loc[r, "wrong_k"] /
                        g.loc[r, "wrong_n"] * 100), xytext=(0, 6), textcoords="offset points", ha="center",
                        fontsize=6, color=MUTED, rotation=90)
    for a, title in [(a1, "Accuracy vs truth per round: model and three fixed rules"),
                     (a2, "Model accuracy on the stocks each rule gets wrong (k/n)")]:
        a.axhline(50, color=MUTED, linewidth=1, linestyle=(0, (4, 3)))
        a.axvline(3.9, color=GRID, linewidth=1)
        a.set_xticks([x[r] for r in rounds], [r[:7] for r in rounds], fontsize=8)
        a.set_ylim(0, 128)
        a.set_yticks(range(0, 101, 20))
        a.set_title(title, fontsize=10, loc="left", color=INK)
        a.text(1.5, 127, "decision before cutoff\n(holding in 2025)", ha="center", va="top", fontsize=8, color=MUTED)
        a.text(5.8, 127, "after cutoff (control)\n2026-08 excluded", ha="center", va="top", fontsize=8, color=MUTED)
        a.grid(axis="y", color=GRID, linewidth=0.8)
        a.set_axisbelow(True)
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
        a.tick_params(colors=MUTED)
    a1.set_ylabel("% of the 40 scored stocks (median left out)")
    a1.text(-0.4, 47.5, "50% = coin flip if answers were independent (they are not)", fontsize=7, color=MUTED)
    h, l = a1.get_legend_handles_labels()
    fig.legend(h, l, frameon=False, fontsize=8, loc="lower center", ncol=4, bbox_to_anchor=(0.5, 0.035))
    fig.text(0.01, 0.01, "Source: src/14_fig_recall_vs_rules.py from results/agent/recall_rules.md (08) and "
             "recall_accuracy.md (07). Rounds are the unit: 4 before, 3 after; no test shown.", fontsize=7, color=MUTED)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(OUT, dpi=150)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
