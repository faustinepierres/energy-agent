"""12_verification_workbook.py — a hand-check workbook of 09_score_allocations.py.

Run:  uv run --with openpyxl python src/12_verification_workbook.py [OUT]
(openpyxl is loaded for this run only; pyproject.toml and uv.lock are not changed.)
OUT defaults to results/verification.xlsx. Saved workbooks are never overwritten, so a later run with more scored
rounds writes a new file:
  results/verification.xlsx             (2026-12-01) 8 historical rounds and both Live 1 arms
  results/verification_with_live2.xlsx  (2026-12-06) the same plus both Live 2 arms

Sheets
  inputs         raw rows the scoring used, copied from data/raw (entry-date open, exit-date close) with the
                 source file per row; the allocations and cash from each committed reply file; the round table
                 and BUDGET from src/energy_agent/rounds.py.
  calc           every scoring step as live Excel formulas on the inputs sheet (no hard-coded results).
  python_output  the numbers 09 produced: per-stock returns from data/derived/outcomes/<round>.csv, and the
                 per-round and per-period scores from 09's own scores() and perm_p() run on those files
                 (same order and seed as 09's main(), so the p-values match results/allocation_scores.md).
  diff           calc minus python_output for each number, plus an |diff| < 1e-8 flag.
  notes          one line per formula: what it does and the 09 line it matches.

Covers every round with a saved outcome file in data/derived/outcomes/ (i.e. every round 09 has scored).
Market caps are not in it: no file in the pipeline holds them (plan.md: "Market-cap source and date: none"),
and 09 does not use them. Reads only; writes only OUT (refused if it exists).
Env override: OUTCOMES_DIR (read outcome files from another folder, as 09 does; default data/derived/outcomes).
"""

import importlib.util
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from energy_agent.rounds import BUDGET, LIVE_DATES, LIVE_PRICE_FILES, NAMED_ARM, PERSONAS, ROUNDS, ratings_dir

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / (sys.argv[1] if len(sys.argv) > 1 else "verification.xlsx")
OUTCOMES = Path(os.environ.get("OUTCOMES_DIR", ROOT / "data" / "derived" / "outcomes"))  # same override as 09
spec = importlib.util.spec_from_file_location("score09", ROOT / "src" / "09_score_allocations.py")
s09 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s09)

ARIAL = Font(name="Arial", size=10)
BOLD = Font(name="Arial", size=10, bold=True)
BLUE = Font(name="Arial", size=10, color="0000FF")      # copied input values
GREEN = Font(name="Arial", size=10, color="008000")     # formulas pulling from another sheet
HEAD_FILL = PatternFill("solid", fgColor="DDDDDD")
PCT, PRICE = "0.0000%", "0.00000000"
SHORT = {"risk-averse": "ra", "neutral": "ne", "risk-lover": "rl"}


def scored_rounds() -> list[str]:
    rids = [d for d in ROUNDS] + [f"{d}_{NAMED_ARM}" for d in LIVE_DATES]
    keep = [r for r in rids if (OUTCOMES / f"{r}.csv").exists()]
    print(f"rounds with a saved outcome file: {len(keep)} of {len(rids)} "
          f"(skipped, no outcome yet: {[r for r in rids if r not in keep]})")
    return keep


def header(ws, row, cols):
    for j, h in enumerate(cols, 1):
        c = ws.cell(row, j, h)
        c.font, c.fill = BOLD, HEAD_FILL


def put(ws, row, col, value, font=ARIAL, fmt=None):
    c = ws.cell(row, col, value)
    c.font = font
    if fmt:
        c.number_format = fmt
    return c


def main() -> None:
    if OUT.exists():
        sys.exit(f"ERROR: {OUT} exists; not overwriting")
    rids = scored_rounds()
    info = {}
    for r in rids:
        meta = json.loads((ratings_dir() / r / "meta.json").read_text())
        d = meta["decision_date"]
        test, entry, exit_ = ROUNDS[d]
        info[r] = dict(decision=d, test=test + (" (named arm)" if meta.get("arm") == NAMED_ARM else ""),
                       entry=entry, exit=exit_, file=LIVE_PRICE_FILES[d] if d in LIVE_DATES else "prices.csv",
                       key=json.loads((ratings_dir() / r / "key.json").read_text())["codes"])

    wb = Workbook()
    # ---------------- inputs ----------------
    wi = wb.active
    wi.title = "inputs"
    put(wi, 1, 1, "BUDGET", BOLD)
    put(wi, 1, 2, BUDGET, BLUE, "#,##0")
    put(wi, 1, 3, "source: src/energy_agent/rounds.py BUDGET")
    budget = "inputs!$B$1"

    # Round table (rows 4..)
    put(wi, 3, 1, "Round table (src/energy_agent/rounds.py ROUNDS, LIVE_PRICE_FILES; arm from meta.json)", BOLD)
    rt_cols = ["round_id", "test", "entry_date", "exit_date", "price_file", "in_before", "in_after", "in_after_3",
               "source"]
    header(wi, 4, rt_cols)
    rt0 = 5
    for i, r in enumerate(rids):
        row = rt0 + i
        t = info[r]["test"]
        vals = [r, t, info[r]["entry"], info[r]["exit"], info[r]["file"], int(t == "before cutoff"),
                int(t == "after cutoff"), int(t == "after cutoff" and r != s09.FIRST_AFTER),
                f"src/energy_agent/rounds.py; data/derived/ratings/{r}/meta.json"]
        for j, v in enumerate(vals, 1):
            put(wi, row, j, v, BLUE if j < 9 else ARIAL)
    rt1 = rt0 + len(rids) - 1
    RT = lambda col: f"inputs!${col}${rt0}:${col}${rt1}"  # noqa: E731

    # Raw price rows: columns K..Q
    raw_cols = ["source_file", "date", "ticker", "group", "open", "close", "role"]
    pc = 11
    put(wi, 3, pc, "Raw price rows copied from data/raw (only the entry-date and exit-date rows of the 41 stocks)",
        BOLD)
    for j, h in enumerate(raw_cols):
        c = wi.cell(4, pc + j, h)
        c.font, c.fill = BOLD, HEAD_FILL
    raw_cache, seen, prow = {}, set(), 5
    for r in rids:
        f = info[r]["file"]
        if f not in raw_cache:
            raw_cache[f] = pd.read_csv(ROOT / "data" / "raw" / f, dtype={"date": str})
            print(f"read data/raw/{f}: {len(raw_cache[f])} rows")
        tickers = set(info[r]["key"].values())
        for role, d in (("entry (open used)", info[r]["entry"]), ("exit (close used)", info[r]["exit"])):
            if (f, d) in seen:
                continue
            seen.add((f, d))
            sub = raw_cache[f]
            sub = sub[(sub["date"] == d) & sub["ticker"].isin(tickers)].sort_values("ticker")
            print(f"  {f} {d}: kept {len(sub)} rows (the 41 stocks on the {role.split()[0]} date; SPY and other dates dropped)")
            assert len(sub) == len(tickers)
            for _, x in sub.iterrows():
                for j, v in enumerate([f, x["date"], x["ticker"], x["group"], float(x["open"]), float(x["close"]), role]):
                    put(wi, prow, pc + j, v, BLUE, PRICE if j in (4, 5) else None)
                prow += 1
    p0, p1 = 5, prow - 1
    PR = lambda col: f"inputs!${col}${p0}:${col}${p1}"  # noqa: E731  K file, L date, M ticker, O open, P close

    # Allocations: columns S..W ; cash: Y..AB
    ac = 19
    put(wi, 3, ac, "Allocations (non-zero positions) from each committed reply file, codes mapped by key.json", BOLD)
    for j, h in enumerate(["round_id", "persona", "ticker", "usd", "source_file"]):
        c = wi.cell(4, ac + j, h)
        c.font, c.fill = BOLD, HEAD_FILL
    cc = 25
    put(wi, 3, cc, "Cash per reply", BOLD)
    for j, h in enumerate(["round_id", "persona", "cash", "source_file"]):
        c = wi.cell(4, cc + j, h)
        c.font, c.fill = BOLD, HEAD_FILL
    arow = crow = 5
    for r in rids:
        for p in PERSONAS:
            src = f"data/derived/ratings/{r}/{p}.reply.json (+ key.json)"
            rec = json.loads((ratings_dir() / r / f"{p}.reply.json").read_text())
            for code, v in sorted(rec["parsed"]["positions"].items(), key=lambda kv: info[r]["key"][kv[0]]):
                if v["usd"] == 0:
                    continue
                for j, val in enumerate([r, p, info[r]["key"][code], v["usd"], src]):
                    put(wi, arow, ac + j, val, BLUE if j < 4 else ARIAL, "#,##0" if j == 3 else None)
                arow += 1
            for j, val in enumerate([r, p, rec["parsed"]["cash"], src]):
                put(wi, crow, cc + j, val, BLUE if j < 3 else ARIAL, "#,##0" if j == 2 else None)
            crow += 1
    a0, a1, c0, c1 = 5, arow - 1, 5, crow - 1
    AL = lambda col: f"inputs!${col}${a0}:${col}${a1}"  # noqa: E731  S round, T persona, U ticker, V usd
    CA = lambda col: f"inputs!${col}${c0}:${col}${c1}"  # noqa: E731  Y round, Z persona, AA cash
    missing = [r for r in [d for d in ROUNDS] + [f"{d}_{NAMED_ARM}" for d in LIVE_DATES] if r not in rids]
    put(wi, 2, 1, "Not included: market caps (no file in the pipeline holds them; 09 does not use them)"
                  + (f"; rounds with no outcome file yet: {', '.join(missing)}." if missing else "."),
        Font(name="Arial", size=10, italic=True))
    print(f"inputs: {len(rids)} rounds, {p1 - p0 + 1} raw price rows, {a1 - a0 + 1} allocation rows, "
          f"{c1 - c0 + 1} cash rows")

    # ---------------- calc ----------------
    wc = wb.create_sheet("calc")
    put(wc, 1, 1, "Block 1: one row per round and stock", BOLD)
    cols1 = ["round_id", "ticker", "price_file", "entry_date", "exit_date", "entry_open", "exit_close", "ret",
             "rbar", "excess"]
    for p in PERSONAS:
        s = SHORT[p]
        cols1 += [f"usd_{s}", f"invested_{s}", f"w_{s}", f"skill_part_{s}", f"total_part_{s}"]
    header(wc, 2, cols1)
    r0 = 3
    row = r0
    stock_rows = []
    for r in rids:
        for t in sorted(info[r]["key"].values()):
            stock_rows.append((r, t))
    n1 = len(stock_rows)
    r1 = r0 + n1 - 1
    A_ = f"$A${r0}:$A${r1}"
    for r, t in stock_rows:
        R = row
        put(wc, R, 1, r)
        put(wc, R, 2, t)
        put(wc, R, 3, f"=INDEX({RT('E')},MATCH($A{R},{RT('A')},0))", GREEN)
        put(wc, R, 4, f"=INDEX({RT('C')},MATCH($A{R},{RT('A')},0))", GREEN)
        put(wc, R, 5, f"=INDEX({RT('D')},MATCH($A{R},{RT('A')},0))", GREEN)
        put(wc, R, 6, f"=SUMIFS({PR('O')},{PR('K')},$C{R},{PR('L')},$D{R},{PR('M')},$B{R})", GREEN, PRICE)
        put(wc, R, 7, f"=SUMIFS({PR('P')},{PR('K')},$C{R},{PR('L')},$E{R},{PR('M')},$B{R})", GREEN, PRICE)
        put(wc, R, 8, f"=G{R}/F{R}-1", fmt=PCT)
        put(wc, R, 9, f"=AVERAGEIF({A_},$A{R},$H${r0}:$H${r1})", fmt=PCT)
        put(wc, R, 10, f"=H{R}-I{R}", fmt=PCT)
        for k, p in enumerate(PERSONAS):
            b = 11 + 5 * k
            L = [get_column_letter(b + i) for i in range(5)]
            put(wc, R, b, f'=SUMIFS({AL("V")},{AL("S")},$A{R},{AL("T")},"{p}",{AL("U")},$B{R})', GREEN, "#,##0")
            put(wc, R, b + 1, f'={budget}-SUMIFS({CA("AA")},{CA("Y")},$A{R},{CA("Z")},"{p}")', GREEN, "#,##0")
            put(wc, R, b + 2, f"=IF({L[1]}{R}>0,{L[0]}{R}/{L[1]}{R},0)", fmt=PCT)
            put(wc, R, b + 3, f"={L[2]}{R}*J{R}", fmt=PCT)
            put(wc, R, b + 4, f"={L[0]}{R}/{budget}*H{R}", GREEN, PCT)
        row += 1

    # Block 2: per round
    b2 = r1 + 3
    put(wc, b2, 1, "Block 2: one row per round", BOLD)
    cols2 = ["round_id", "test", "benchmark"] + [f"{h}_{SHORT[p]}" for p in PERSONAS for h in ("skill", "total")] \
        + ["in_before", "in_after", "in_after_3"]
    header(wc, b2 + 1, cols2)
    q0 = b2 + 2
    for i, r in enumerate(rids):
        R = q0 + i
        put(wc, R, 1, r)
        put(wc, R, 2, f"=INDEX({RT('B')},MATCH($A{R},{RT('A')},0))", GREEN)
        put(wc, R, 3, f"=AVERAGEIF({A_},$A{R},$H${r0}:$H${r1})", fmt=PCT)
        for k, p in enumerate(PERSONAS):
            inv = get_column_letter(12 + 5 * k)
            sk = get_column_letter(14 + 5 * k)
            to = get_column_letter(15 + 5 * k)
            put(wc, R, 4 + 2 * k, f'=IF(INDEX(${inv}${r0}:${inv}${r1},MATCH($A{R},{A_},0))>0,'
                                  f'SUMIF({A_},$A{R},${sk}${r0}:${sk}${r1}),"n/a")', fmt=PCT)
            put(wc, R, 5 + 2 * k, f"=SUMIF({A_},$A{R},${to}${r0}:${to}${r1})-$C{R}", fmt=PCT)
        for j, col in enumerate("FGH"):
            put(wc, R, 10 + j, f"=INDEX({RT(col)},MATCH($A{R},{RT('A')},0))", GREEN)
    q1 = q0 + len(rids) - 1

    # Block 3: per period
    b3 = q1 + 3
    put(wc, b3, 1, "Block 3: per period (mean over rounds; permutation p is not recomputed here, see notes)", BOLD)
    header(wc, b3 + 1, ["period", "persona", "rounds used", "mean selection skill", "mean total excess"])
    periods = [("before cutoff (4 rounds)", "J"), ("after cutoff (4 rounds)", "K"),
               ("after cutoff without 2026-06-30 (3 rounds)", "L")]
    s0 = b3 + 2
    R = s0
    period_rows = []
    for name, flag in periods:
        for k, p in enumerate(PERSONAS):
            sk, to = get_column_letter(4 + 2 * k), get_column_letter(5 + 2 * k)
            F = f"${flag}${q0}:${flag}${q1}"
            put(wc, R, 1, name)
            put(wc, R, 2, p)
            put(wc, R, 3, f"=SUM({F})")
            put(wc, R, 4, f"=AVERAGEIFS(${sk}${q0}:${sk}${q1},{F},1)", fmt=PCT)
            put(wc, R, 5, f"=AVERAGEIFS(${to}${q0}:${to}${q1},{F},1)", fmt=PCT)
            period_rows.append((name, p, R))
            R += 1
    s1 = R - 1

    # Block 4: before minus after
    b4 = s1 + 3
    put(wc, b4, 1, "Block 4: before minus after (difference in mean selection skill)", BOLD)
    header(wc, b4 + 1, ["persona", "before − after (4 rounds)", "before − after (without 2026-06-30)"])
    t0 = b4 + 2
    for k, p in enumerate(PERSONAS):
        R = t0 + k
        rb, ra4, ra3 = s0 + k, s0 + 3 + k, s0 + 6 + k
        put(wc, R, 1, p)
        put(wc, R, 2, f"=D{rb}-D{ra4}", fmt=PCT)
        put(wc, R, 3, f"=D{rb}-D{ra3}", fmt=PCT)

    # ---------------- python_output ----------------
    wp = wb.create_sheet("python_output")
    done = {}
    for r in rids:
        df = pd.read_csv(OUTCOMES / f"{r}.csv").set_index("ticker")
        cash = {p: json.loads((ratings_dir() / r / f"{p}.reply.json").read_text())["parsed"]["cash"] for p in PERSONAS}
        done[r] = (df, cash, s09.scores(df, cash))
    put(wp, 1, 1, "Block 1: per-stock return, from data/derived/outcomes/<round_id>.csv (written by 09, 8 decimals)",
        BOLD)
    header(wp, 2, ["round_id", "ticker", "ret"])
    for i, (r, t) in enumerate(stock_rows):
        put(wp, r0 + i, 1, r)
        put(wp, r0 + i, 2, t)
        put(wp, r0 + i, 3, float(done[r][0].loc[t, "ret"]), BLUE, PCT)
    put(wp, b2, 1, "Block 2: per round, from 09's scores() on the saved outcome files", BOLD)
    header(wp, b2 + 1, ["round_id", "test", "benchmark"] + [f"{h}_{SHORT[p]}" for p in PERSONAS
                                                           for h in ("skill", "total")])
    for i, r in enumerate(rids):
        R = q0 + i
        df, cash, sc = done[r]
        put(wp, R, 1, r)
        put(wp, R, 2, info[r]["test"])
        put(wp, R, 3, float(df["ret"].mean()), BLUE, PCT)
        for k, p in enumerate(PERSONAS):
            put(wp, R, 4 + 2 * k, sc[p]["skill"] if sc[p]["skill"] is not None else "n/a", BLUE, PCT)
            put(wp, R, 5 + 2 * k, sc[p]["total"], BLUE, PCT)
    # periods: same order and seed as 09's main(), so the p-values reproduce allocation_scores.md
    rng = np.random.default_rng(s09.SEED)
    hist = [r for r in rids if r in ROUNDS]
    members = {"before cutoff (4 rounds)": [r for r in hist if ROUNDS[r][0] == "before cutoff"],
               "after cutoff (4 rounds)": [r for r in hist if ROUNDS[r][0] == "after cutoff"],
               "after cutoff without 2026-06-30 (3 rounds)": [r for r in hist if ROUNDS[r][0] == "after cutoff"
                                                              and r != s09.FIRST_AFTER]}
    put(wp, b3, 1, "Block 3: per period, from 09's perm_p() (same order and seed as its main())", BOLD)
    header(wp, b3 + 1, ["period", "persona", "rounds used", "mean selection skill", "mean total excess",
                        "permutation p (not recomputed in calc)"])
    means = {}
    for name, p, R in period_rows:
        rr = members[name]
        m, pv = s09.perm_p([(done[r][0], done[r][1]) for r in rr], p, rng)
        tot = float(np.mean([done[r][2][p]["total"] for r in rr]))
        means[(name, p)] = m
        for j, v in enumerate([name, p, len(rr), m, tot, pv], 1):
            put(wp, R, j, v, BLUE if j > 2 else ARIAL, PCT if j in (4, 5) else ("0.000" if j == 6 else None))
    put(wp, b4, 1, "Block 4: before minus after", BOLD)
    header(wp, b4 + 1, ["persona", "before − after (4 rounds)", "before − after (without 2026-06-30)"])
    for k, p in enumerate(PERSONAS):
        b = means[("before cutoff (4 rounds)", p)]
        put(wp, t0 + k, 1, p)
        put(wp, t0 + k, 2, b - means[("after cutoff (4 rounds)", p)], BLUE, PCT)
        put(wp, t0 + k, 3, b - means[("after cutoff without 2026-06-30 (3 rounds)", p)], BLUE, PCT)

    # ---------------- diff ----------------
    wd = wb.create_sheet("diff")
    put(wd, 1, 1, "calc minus python_output, same cell positions. ok = |diff| < 1e-8 (09 saves ret to 8 decimals, so rounding alone can differ by up to 5e-9; "
                  "the scores are computed from those rounded returns). Summary:", BOLD)
    cells, ok_ranges = [], []  # compared cells; ok-column ranges for the summary

    def dblock(title, top, first_row, last_row, labels, numcols):
        put(wd, top, 1, title, BOLD)
        header(wd, top + 1, labels + [f"diff {h}" for h in numcols] + [f"ok {h}" for h in numcols])
        for R in range(first_row, last_row + 1):
            for j in range(len(labels)):
                put(wd, R, j + 1, f"=calc!{get_column_letter(j + 1)}{R}", GREEN)
            for i, (h, src_col) in enumerate(numcols.items()):
                dc = len(labels) + 1 + i
                oc = len(labels) + 1 + len(numcols) + i
                put(wd, R, dc, f"=calc!{src_col}{R}-python_output!{src_col}{R}", GREEN, "0.00E+00")
                put(wd, R, oc, f"=IF(ABS({get_column_letter(dc)}{R})<1E-8,1,0)")
                cells.append((R, oc))
        for i in range(len(numcols)):
            oc = get_column_letter(len(labels) + 1 + len(numcols) + i)
            ok_ranges.append(f"{oc}{first_row}:{oc}{last_row}")

    dblock("Block 1: per-stock return", 2, r0, r1, ["round_id", "ticker"], {"ret": "H"})
    # calc block1 ret is col H; python ret is col C -> fix those formulas to point at python col C
    for R in range(r0, r1 + 1):
        wd.cell(R, 3).value = f"=calc!H{R}-python_output!C{R}"
    blk2 = {"benchmark": "C"}
    for k, p in enumerate(PERSONAS):
        blk2[f"skill_{SHORT[p]}"] = get_column_letter(4 + 2 * k)
        blk2[f"total_{SHORT[p]}"] = get_column_letter(5 + 2 * k)
    dblock("Block 2: per round", b2, q0, q1, ["round_id"], blk2)
    dblock("Block 3: per period", b3, s0, s1, ["period", "persona"],
           {"rounds used": "C", "mean selection skill": "D", "mean total excess": "E"})
    dblock("Block 4: before minus after", b4, t0, t0 + 2, ["persona"],
           {"before − after (4 rounds)": "B", "before − after (without 2026-06-30)": "C"})
    put(wd, 1, 9, "checks passed")
    put(wd, 1, 10, "=SUM(" + ",".join(ok_ranges) + ")")
    put(wd, 1, 11, "of")
    put(wd, 1, 12, len(cells), BLUE)

    # ---------------- notes ----------------
    wn = wb.create_sheet("notes")
    header(wn, 1, ["sheet", "column / cells", "formula (first row)", "plain English", "09_score_allocations.py line"])
    first = r0
    n = [
        ("calc", "C price_file", wc.cell(first, 3).value, "Which raw price file this round uses (prices.csv for "
         "historical rounds, prices_live.csv for Live 1, prices_live_2026-11-27.csv for Live 2).", "main(): live[d] if d in LIVE_DATES else hist, line 146"),
        ("calc", "D entry_date, E exit_date", wc.cell(first, 4).value, "Entry and exit dates of the round, from the "
         "round table.", "load_round(): _, entry, exit_ = ROUNDS[...], line 73"),
        ("calc", "F entry_open", wc.cell(first, 6).value, "The stock's adjusted open on the entry date, looked up in "
         "the raw rows by file, date and ticker.", "line 75 (o = ... ['open'])"),
        ("calc", "G exit_close", wc.cell(first, 7).value, "The stock's adjusted close on the exit date.",
         "line 76 (c = ... ['close'])"),
        ("calc", "H ret", wc.cell(first, 8).value, "Return from entry open to exit close.",
         "line 81 (df['ret'] = exit_close / entry_open - 1)"),
        ("calc", "I rbar", wc.cell(first, 9).value, "Benchmark: equal-weighted mean return of the round's 41 stocks.",
         "line 104 (df['ret'].mean())"),
        ("calc", "J excess", wc.cell(first, 10).value, "Stock return minus the benchmark.",
         "line 104 (ex = df['ret'] - df['ret'].mean())"),
        ("calc", "K/P/U usd_<persona>", wc.cell(first, 11).value, "Dollars the persona put in this stock (0 if "
         "not held).", "lines 68 and 83 (amounts by ticker, fillna(0))"),
        ("calc", "L/Q/V invested_<persona>", wc.cell(first, 12).value, "Money invested: $100,000 minus the "
         "persona's cash.", "line 108 (invested = BUDGET - cash[p])"),
        ("calc", "M/R/W w_<persona>", wc.cell(first, 13).value, "Invested weight: dollars in the stock divided by "
         "money invested.", "line 109 (a / invested)"),
        ("calc", "N/S/X skill_part_<persona>", wc.cell(first, 14).value, "This stock's contribution to selection "
         "skill: weight times excess return.", "line 109 ((a / invested) @ ex)"),
        ("calc", "O/T/Y total_part_<persona>", wc.cell(first, 15).value, "This stock's contribution to the whole "
         "portfolio return (cash earns 0).", "line 110 (a / BUDGET @ df['ret'])"),
        ("calc", "Block 2 benchmark", wc.cell(q0, 3).value, "Round benchmark (same as rbar).",
         "line 104; reported at line 165"),
        ("calc", "Block 2 skill_<persona>", wc.cell(q0, 4).value, "Selection skill: sum of the skill parts; 'n/a' "
         "if nothing invested.", "line 109 (... if invested > 0 else None)"),
        ("calc", "Block 2 total_<persona>", wc.cell(q0, 5).value, "Total excess: portfolio return minus the "
         "benchmark.", "line 110 (... - df['ret'].mean())"),
        ("calc", "Block 2 in_before / in_after / in_after_3", wc.cell(q0, 10).value, "Which period the round belongs "
         "to (1 = yes); live rounds are in none.", "lines 170-173 (periods)"),
        ("calc", "Block 3 rounds used", wc.cell(s0, 3).value, "Number of rounds in the period.",
         "line 189 (len(rids))"),
        ("calc", "Block 3 mean selection skill", wc.cell(s0, 4).value, "Mean of the per-round skills in the period "
         "(rounds with nothing invested are skipped).", "line 186 via perm_p, line 128 (np.mean(obs))"),
        ("calc", "Block 3 mean total excess", wc.cell(s0, 5).value, "Mean of the per-round total excess.",
         "line 187 (tot = np.mean(...))"),
        ("python_output", "Block 3 permutation p", "(value only)", "One-sided permutation p-value. Not rebuilt in "
         "Excel: it needs 10,000 seeded shuffles. Value from 09's perm_p() with seed 20261121.",
         "lines 114-128 (perm_p), seed line 36"),
        ("calc", "Block 4 before − after", wc.cell(t0, 2).value, "Mean skill before the cutoff minus mean skill "
         "after.", "lines 196-197 (b - a4, b - a3)"),
        ("diff", "diff columns", wd.cell(r0, 3).value, "calc value minus the python value in the same cell.",
         "n/a (check)"),
        ("diff", "ok columns", wd.cell(r0, 4).value, "1 if the difference is below 1e-8 in absolute value (rounding of the saved returns to 8 decimals can reach 5e-9).",
         "n/a (check)"),
        ("diff", "J1 checks passed", wd.cell(1, 10).value, "Number of ok cells; should equal L1.", "n/a (check)"),
    ]
    for i, rowvals in enumerate(n, 2):
        for j, v in enumerate(rowvals, 1):
            c = put(wn, i, j, v)
            if j == 3:
                c.data_type = "s"  # show the formula as text, not evaluate it
    for ws in wb.worksheets:
        ws.freeze_panes = None
        for col in range(1, ws.max_column + 1):
            ws.column_dimensions[get_column_letter(col)].width = 14
    wn.column_dimensions["C"].width = 60
    wn.column_dimensions["D"].width = 70
    wn.column_dimensions["E"].width = 45
    wb.calculation.fullCalcOnLoad = True
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("xb") as f:
        wb.save(f)
    print(f"wrote {OUT}: {n1} stock rows, {len(rids)} rounds, {len(cells)} compared numbers")


if __name__ == "__main__":
    main()
