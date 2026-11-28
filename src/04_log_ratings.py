"""04_log_ratings.py — write-once logging around every sub-agent allocation call.

  prepare <decision_date> [--round N] [--snapshot PATH] [--arm anonymised|live-named]
      Before any call. Anonymises the round's snapshot (codes A01.., no group column, no dates),
      builds the one message all three sub-agents get, runs the leak checks, and saves to
      data/derived/ratings/<decision_date>/:
        meta.json  key.json  snapshot_shown.csv  message.txt  personas/<persona>.md
      key.json (code -> ticker, round -> date) is never shown to a sub-agent.
      --arm live-named (2026-11-20 only): real tickers and group column, still "Round 9", no date;
      saved to data/derived/ratings/2026-11-20_live-named/.

  call <round_id>       (round_id = decision date, or 2026-11-20_live-named)
      Runs the three calls in the clean folder (~/energy-ratings) with claude -p --agent <persona>
      --model claude-opus-5-5 --tools "" and records each reply right after it (see record).
      Saves <persona>.call.json before and <persona>.cli_output.json after each call.
      The live-named arm refuses to run until all three anonymised live replies are saved.

  record <round_id> <persona> <agentId or session id>
      Right after each call. Reads the sub-agent's Claude Code transcript (source of truth for the
      message received, tool calls, models, timestamps and reply) and saves <persona>.reply.json.
      Exit 1 if the reply is invalid or the message received differs; exit 2 (STOP) if the model
      is not claude-opus-5-5.

Every file is created with mode "x" (fails if it exists) and made read-only.
Env overrides for dry runs: RATINGS_DIR, CLAUDE_TRANSCRIPTS_DIR, CLEAN_DIR, CLEAN_TRANSCRIPTS_DIR, CLAUDE_BIN.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from energy_agent.checks import print_checks, static_checks
from energy_agent.rounds import (FEEDBACK_FROM, build_feedback, build_message_with_feedback, message_for, NAMED_ARM, ROUNDS, named_view, round_id, round_number, stock_groups, AGENTS_DIR, PERSONAS, ROOT, anonymise, build_message, make_key,
                                 parse_reply, ratings_dir, round_seed, sha256, snapshot_text,
                                 validate_allocation, forbidden_columns)
from energy_agent.transcripts import EXPECTED_MODEL, find_agent_transcript, parse_transcript

PLAN = ROOT / "plan.md"
CLEAN_DIR = Path(os.environ.get("CLEAN_DIR", Path.home() / "energy-ratings"))
CLAUDE_BIN = os.environ.get("CLAUDE_BIN", "claude")


def clean_transcripts_dir() -> Path:
    if os.environ.get("CLEAN_TRANSCRIPTS_DIR"):
        return Path(os.environ["CLEAN_TRANSCRIPTS_DIR"])
    return Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(CLEAN_DIR))


def call(rid: str) -> int:
    """Run the three allocation calls for a prepared round in the clean folder, recording each.

    Variant 2A from the tools test: claude -p --agent <persona> --model claude-opus-5-5 --tools ""
    in ~/energy-ratings, message on stdin, fixed session id so the transcript can be found.
    """
    folder = ratings_dir() / rid
    meta = json.loads((folder / "meta.json").read_text())
    if meta.get("arm") == NAMED_ARM:  # plan.md: named arm only after all anonymised live replies are saved
        anon = ratings_dir() / meta["decision_date"]
        missing = [p for p in PERSONAS if not (anon / f"{p}.reply.json").exists()]
        if missing:
            print(f"ERROR: run the anonymised live round first; no saved reply for {missing} in {anon}")
            return 1
    # the clean folder must hold exactly the project's agent files (allocation personas + recall), unchanged,
    # and the allocation personas must equal this round's frozen copies
    found = sorted(str(p.relative_to(CLEAN_DIR)) for p in CLEAN_DIR.rglob("*") if p.is_file())
    expected = sorted(f".claude/agents/{f.name}" for f in AGENTS_DIR.glob("*.md"))  # mirror of the project's agents
    if found != expected:
        print(f"ERROR: {CLEAN_DIR} should contain only {expected}, found {found}")
        return 1
    for f in AGENTS_DIR.glob("*.md"):
        if (CLEAN_DIR / ".claude" / "agents" / f.name).read_text() != f.read_text():
            print(f"ERROR: {CLEAN_DIR}/.claude/agents/{f.name} differs from the project's file")
            return 1
    for p in PERSONAS:
        if (CLEAN_DIR / ".claude" / "agents" / f"{p}.md").read_text() != (folder / "personas" / f"{p}.md").read_text():
            print(f"ERROR: {CLEAN_DIR}/.claude/agents/{p}.md differs from this round's frozen persona copy")
            return 1
    os.environ["CLAUDE_TRANSCRIPTS_DIR"] = str(clean_transcripts_dir())
    msg_file = CLEAN_DIR / "message.txt"
    worst = 0
    try:
        for p in PERSONAS:
            if (folder / f"{p}.reply.json").exists():
                print(f"[call] {p}: reply already recorded; skipped")
                continue
            message = message_for(folder, p)  # own feedback block in Live 2; same message otherwise
            with msg_file.open("x") as f:
                f.write(message)
            sid = str(uuid.uuid4())
            cmd = [CLAUDE_BIN, "-p", "--agent", p, "--model", EXPECTED_MODEL, "--tools", "",
                   "--session-id", sid, "--output-format", "json"]
            write_once(folder / f"{p}.call.json", json.dumps({
                "persona": p, "session_id": sid, "cwd": str(CLEAN_DIR), "command": cmd, "stdin": "message.txt",
                "started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}, indent=2))
            print(f"[call] {p}: running claude -p (session {sid})")
            res = subprocess.run(cmd, cwd=CLEAN_DIR, input=message, capture_output=True, text=True, timeout=900)
            write_once(folder / f"{p}.cli_output.json", json.dumps({
                "returncode": res.returncode, "stdout": res.stdout, "stderr": res.stderr}, indent=2))
            if res.returncode != 0:
                print(f"ERROR: claude exited {res.returncode} for {p}: {res.stderr[:300]}")
                return 1
            msg_file.unlink()
            code = record(rid, p, sid)
            if code == 2:
                return 2  # wrong model: stop the round and tell the user
            worst = max(worst, code)
    finally:
        msg_file.unlink(missing_ok=True)
    return worst


def write_once(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as f:
        f.write(text)
    path.chmod(0o444)
    print(f"  saved {path}")



def prepare(decision_date: str, round_number: int, snapshot_path: Path, arm: str = "anonymised") -> None:
    rid = round_id(decision_date, arm)
    folder = ratings_dir() / rid
    if folder.exists():
        sys.exit(f"ERROR: {folder} already exists; a round is prepared only once.")
    src_text = snapshot_path.read_text()
    snap = pd.read_csv(snapshot_path)
    print(f"[prepare] source snapshot {snapshot_path}: {len(snap)} rows, columns {list(snap.columns)}")
    bad = [c for c in forbidden_columns(snap.columns) if c.lower() != "group"]
    if bad:
        sys.exit(f"ERROR: snapshot has price-level columns {bad} (AGENTS.md: returns and ratios only)")

    named = arm == NAMED_ARM
    if named:
        key = {t: t for t in sorted(snap["ticker"])}  # labels are the real tickers
        shown = named_view(snap)
        print(f"[prepare] live-named arm: real tickers and group column kept -> {len(shown)} rows")
    else:
        key = make_key(snap["ticker"].tolist(), decision_date)
        shown = anonymise(snap, key)
        print(f"[prepare] anonymised: dropped group column, {len(key)} tickers -> codes "
              f"(seed {round_seed(decision_date)}) -> {len(shown)} rows")
    shown_csv = snapshot_text(shown)
    message = build_message(round_number, shown_csv)
    personas = {p: (AGENTS_DIR / f"{p}.md").read_text() for p in PERSONAS}
    prev = FEEDBACK_FROM.get(decision_date)
    own = {}
    if prev:  # Live 2: each persona's own result in the previous live round of the same arm
        prev_rid = round_id(prev, arm)
        label_of = {t: c for c, t in key.items()}
        own = {p: build_message_with_feedback(round_number, shown_csv, build_feedback(prev_rid, p, label_of))
               for p in PERSONAS}
        print(f"[prepare] feedback from {prev_rid} added to each persona's own message")

    groups = stock_groups()
    ok = True
    for label, msg in ([("shared message", message)] + [(f"message for {p}", m) for p, m in own.items()]):
        checks, warnings = static_checks(msg, shown, shown_csv, personas,
                                         sorted(groups), sorted(set(groups.values())), named=named)
        print(f"[prepare] leak checks on the {label}:")
        ok = print_checks(checks, warnings) and ok
    if not ok:
        sys.exit("ERROR: leak checks failed; nothing saved.")

    meta = {
        "round_id": rid, "arm": arm, "decision_date": decision_date, "round_number": round_number,
        "anonymised": not named,
        "seed": round_seed(decision_date), "source_snapshot": str(snapshot_path),
        "source_snapshot_sha256": sha256(src_text), "snapshot_shown_sha256": sha256(shown_csv),
        "message_sha256": sha256(message), "persona_sha256": {p: sha256(t) for p, t in personas.items()},
        "feedback_from": round_id(prev, arm) if prev else None,
        "messages_sha256": {p: sha256(m) for p, m in own.items()},
        "prepared_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    write_once(folder / "key.json", json.dumps({"round": round_number, "decision_date": decision_date,
                                                "codes": key}, indent=2))
    write_once(folder / "snapshot_shown.csv", shown_csv)
    write_once(folder / "message.txt", message)
    for p, m in own.items():
        write_once(folder / "messages" / f"{p}.txt", m)
    for p, t in personas.items():
        write_once(folder / "personas" / f"{p}.md", t)
    write_once(folder / "meta.json", json.dumps(meta, indent=2))
    print(f"[prepare] done. Messages: {'messages/<persona>.txt (own feedback)' if own else 'message.txt'} "
          f"for each of {PERSONAS}.")


def record(rid: str, persona: str, agent_id: str) -> int:
    """Save <persona>.reply.json. Returns 0 ok, 1 invalid, 2 STOP (wrong model)."""
    folder = ratings_dir() / rid
    meta = json.loads((folder / "meta.json").read_text())
    if persona not in PERSONAS:
        sys.exit(f"ERROR: unknown persona {persona}")
    out = folder / f"{persona}.reply.json"
    if out.exists():
        sys.exit(f"ERROR: {out} already exists; replies are never re-recorded.")
    message = message_for(folder, persona)
    codes = set(json.loads((folder / "key.json").read_text())["codes"])

    path = find_agent_transcript(agent_id)
    t = parse_transcript(path)
    parsed, notes = parse_reply(t.final_reply)
    errors = [n for n in notes if n.startswith("invalid")]
    if parsed is not None:
        errors += validate_allocation(parsed, codes)
    received_identical = t.first_user_message == message

    rec = {
        "round_id": rid, "arm": meta.get("arm", "anonymised"), "decision_date": meta["decision_date"],
        "persona": persona, "agent_id": agent_id,
        "transcript": str(path), "models": sorted(set(t.models)), "requested_models": sorted(t.requested_models),
        "model_ok": t.model_ok, "started_utc": t.first_ts, "finished_utc": t.last_ts,
        "message_received_identical": received_identical,
        "message_received_sha256": sha256(t.first_user_message),
        "tool_calls": [{"name": u["name"], "input": u["input"]} for u in t.tool_uses],
        "raw_reply": t.final_reply, "parse_notes": notes, "parsed": parsed,
        "valid": not errors and received_identical and not t.tool_uses, "errors": errors,
        "recorded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    write_once(out, json.dumps(rec, indent=2))
    print(f"[record] {persona}: models {rec['models']}, tool calls {len(t.tool_uses)}, "
          f"message identical {received_identical}, errors {errors or 'none'}")
    if not t.model_ok:
        print(f"STOP: {persona} used {rec['models']}, expected {EXPECTED_MODEL}. Tell the user.")
        return 2
    return 0 if rec["valid"] else 1


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("decision_date")
    p.add_argument("--round", type=int, help="default: the 'Round N' label from plan.md")
    p.add_argument("--snapshot", type=Path)
    p.add_argument("--arm", default="anonymised", choices=["anonymised", NAMED_ARM])
    c = sub.add_parser("call")
    c.add_argument("round_id", help="decision date, or 2026-11-20_live-named")
    r = sub.add_parser("record")
    r.add_argument("round_id")
    r.add_argument("persona")
    r.add_argument("agent_id")
    a = ap.parse_args()
    if a.cmd == "prepare":
        snap = a.snapshot or ROOT / "data" / "derived" / "snapshots" / f"{a.decision_date}.csv"
        if a.round is None and a.decision_date not in ROUNDS:
            sys.exit(f"ERROR: {a.decision_date} is not a round in plan.md; pass --round")
        try:
            round_id(a.decision_date, a.arm)
        except ValueError as e:
            sys.exit(f"ERROR: {e}")
        prepare(a.decision_date, a.round or round_number(a.decision_date), snap, a.arm)
    elif a.cmd == "call":
        sys.exit(call(a.round_id))
    else:
        sys.exit(record(a.round_id, a.persona, a.agent_id))


if __name__ == "__main__":
    main()
