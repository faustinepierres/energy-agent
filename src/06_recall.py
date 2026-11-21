"""06_recall.py — recall check: what does the model remember about these stocks, with no data given?

  prepare <decision_date>   historical rounds only (2025 and post-cutoff 2026; not the live round)
      Builds the message: real start/end dates of the round's holding period and the 41 real tickers
      (no snapshot, no numbers). Saves to data/derived/ratings/<decision_date>_recall/:
        meta.json  message.txt  personas/recall.md
  call <decision_date>
      One call to the "recall" agent in ~/energy-ratings:
      claude -p --agent recall --model claude-opus-5-5 --tools "" --session-id <uuid>, message on stdin.
      Saves recall.call.json, recall.cli_output.json, recall.reply.json (from the transcript).
  check <decision_date>
      Same checks as the allocation rounds where they apply: hashes unchanged, frozen persona equals
      .claude/agents/recall.md, message received identical, no tool calls, every model claude-opus-5-5,
      every ticker answered exactly once with half top/bottom and confidence 1-3, reply equals transcript.
      Saves recall.added_context.json (email redacted). Dates and tickers in the message are intended.

Every file is write-once and read-only. Truth is computed only by 07_recall_score.py, after the replies
are committed. Env overrides for dry runs: RATINGS_DIR, CLEAN_DIR, CLEAN_TRANSCRIPTS_DIR, CLAUDE_BIN.
"""

import json
import os
import re
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from energy_agent.rounds import (AGENTS_DIR, RECALL_DATES, RECALL_PERSONA, ROUNDS, build_recall_message,
                                 parse_reply, ratings_dir, sha256, stock_groups, validate_recall)
from energy_agent.transcripts import EXPECTED_MODEL, added_context, find_agent_transcript, parse_transcript

CLEAN_DIR = Path(os.environ.get("CLEAN_DIR", Path.home() / "energy-ratings"))
CLAUDE_BIN = os.environ.get("CLAUDE_BIN", "claude")
P = RECALL_PERSONA


def clean_transcripts_dir() -> Path:
    if os.environ.get("CLEAN_TRANSCRIPTS_DIR"):
        return Path(os.environ["CLEAN_TRANSCRIPTS_DIR"])
    return Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(CLEAN_DIR))


def folder_for(d: str) -> Path:
    if d not in RECALL_DATES:
        sys.exit(f"ERROR: {d} is not a historical round (recall rounds: {RECALL_DATES})")
    return ratings_dir() / f"{d}_recall"


def write_once(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as f:
        f.write(text)
    path.chmod(0o444)
    print(f"  saved {path}")


def prepare(d: str) -> None:
    folder = folder_for(d)
    if folder.exists():
        sys.exit(f"ERROR: {folder} already exists; a recall round is prepared only once.")
    _, entry, exit_ = ROUNDS[d]
    tickers = sorted(stock_groups())
    message = build_recall_message(entry, exit_, tickers)
    persona = (AGENTS_DIR / f"{P}.md").read_text()
    print(f"[prepare] recall {d}: holding period {entry} -> {exit_}, {len(tickers)} tickers")
    write_once(folder / "message.txt", message)
    write_once(folder / "personas" / f"{P}.md", persona)
    write_once(folder / "meta.json", json.dumps({
        "round_id": f"{d}_recall", "arm": "recall", "decision_date": d, "test": ROUNDS[d][0],
        "entry": entry, "exit": exit_, "tickers": tickers,
        "message_sha256": sha256(message), "persona_sha256": {P: sha256(persona)},
        "prepared_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}, indent=2))


def call(d: str) -> int:
    folder = folder_for(d)
    if (folder / f"{P}.reply.json").exists():
        print("[call] reply already recorded; nothing to do")
        return 0
    message = (folder / "message.txt").read_text()
    found = sorted(str(p.relative_to(CLEAN_DIR)) for p in CLEAN_DIR.rglob("*") if p.is_file())
    expected = sorted(f".claude/agents/{f.name}" for f in AGENTS_DIR.glob("*.md"))
    if found != expected:
        print(f"ERROR: {CLEAN_DIR} should contain only {expected}, found {found}")
        return 1
    for f in AGENTS_DIR.glob("*.md"):
        if (CLEAN_DIR / ".claude" / "agents" / f.name).read_text() != f.read_text():
            print(f"ERROR: {CLEAN_DIR}/.claude/agents/{f.name} differs from the project's file")
            return 1
    if (CLEAN_DIR / ".claude" / "agents" / f"{P}.md").read_text() != (folder / "personas" / f"{P}.md").read_text():
        print("ERROR: recall persona differs from this round's frozen copy")
        return 1
    msg_file = CLEAN_DIR / "message.txt"
    with msg_file.open("x") as f:
        f.write(message)
    try:
        sid = str(uuid.uuid4())
        cmd = [CLAUDE_BIN, "-p", "--agent", P, "--model", EXPECTED_MODEL, "--tools", "",
               "--session-id", sid, "--output-format", "json"]
        write_once(folder / f"{P}.call.json", json.dumps({
            "persona": P, "session_id": sid, "cwd": str(CLEAN_DIR), "command": cmd, "stdin": "message.txt",
            "started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}, indent=2))
        print(f"[call] recall {d}: running claude -p (session {sid})")
        res = subprocess.run(cmd, cwd=CLEAN_DIR, input=message, capture_output=True, text=True, timeout=900)
        write_once(folder / f"{P}.cli_output.json", json.dumps(
            {"returncode": res.returncode, "stdout": res.stdout, "stderr": res.stderr}, indent=2))
        if res.returncode != 0:
            print(f"ERROR: claude exited {res.returncode}: {res.stderr[:300]}")
            return 1
    finally:
        msg_file.unlink(missing_ok=True)
    return record(d, sid)


def record(d: str, sid: str) -> int:
    folder = folder_for(d)
    meta = json.loads((folder / "meta.json").read_text())
    message = (folder / "message.txt").read_text()
    os.environ["CLAUDE_TRANSCRIPTS_DIR"] = str(clean_transcripts_dir())
    t = parse_transcript(find_agent_transcript(sid))
    parsed, notes = parse_reply(t.final_reply)
    errors = [n for n in notes if n.startswith("invalid")]
    if parsed is not None:
        errors += validate_recall(parsed, set(meta["tickers"]))
    identical = t.first_user_message == message
    rec = {"round_id": meta["round_id"], "arm": "recall", "decision_date": d, "persona": P, "agent_id": sid,
           "transcript": str(t.path), "models": sorted(set(t.models)), "model_ok": t.model_ok,
           "started_utc": t.first_ts, "finished_utc": t.last_ts, "message_received_identical": identical,
           "tool_calls": [{"name": u["name"], "input": u["input"]} for u in t.tool_uses],
           "raw_reply": t.final_reply, "parse_notes": notes, "parsed": parsed,
           "valid": not errors and identical and not t.tool_uses, "errors": errors,
           "recorded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    write_once(folder / f"{P}.reply.json", json.dumps(rec, indent=2))
    print(f"[record] recall {d}: models {rec['models']}, tool calls {len(t.tool_uses)}, "
          f"message identical {identical}, errors {errors or 'none'}")
    if not t.model_ok:
        print(f"STOP: recall used {rec['models']}, expected {EXPECTED_MODEL}. Tell the user.")
        return 2
    return 0 if rec["valid"] else 1


def check(d: str) -> int:
    folder = folder_for(d)
    meta = json.loads((folder / "meta.json").read_text())
    message = (folder / "message.txt").read_text()
    persona = (folder / "personas" / f"{P}.md").read_text()
    _, entry, exit_ = ROUNDS[d]
    checks = [
        ("message.txt hash unchanged", sha256(message) == meta["message_sha256"], ""),
        ("message rebuilt from plan.md dates and stock list is identical",
         message == build_recall_message(entry, exit_, sorted(stock_groups())), ""),
        ("persona copy hash unchanged", sha256(persona) == meta["persona_sha256"][P], ""),
        (".claude/agents/recall.md still equals the frozen copy", (AGENTS_DIR / f"{P}.md").read_text() == persona, ""),
    ]
    f = folder / f"{P}.reply.json"
    if not f.exists():
        checks.append(("reply file exists", False, "missing"))
    else:
        rec = json.loads(f.read_text())
        t = parse_transcript(Path(rec["transcript"]))
        parsed, notes = parse_reply(t.final_reply)
        errs = [n for n in notes if n.startswith("invalid")] + (
            validate_recall(parsed, set(meta["tickers"])) if parsed is not None else [])
        checks += [
            ("message received identical to message.txt", t.first_user_message == message, ""),
            ("no tool calls in transcript", not t.tool_uses, str([u["name"] for u in t.tool_uses]) if t.tool_uses else ""),
            (f"all models {EXPECTED_MODEL}", t.model_ok, str(sorted(set(t.models)))),
            ("every ticker answered exactly once (top/bottom, confidence 1-3)", not errs, "; ".join(errs)),
            ("transcript reply equals saved raw_reply", t.final_reply == rec["raw_reply"], ""),
        ]
        out = folder / f"{P}.added_context.json"
        pieces = added_context(t, persona, message)
        for p in pieces:
            p["sha256"] = sha256(p["text"])
            p["text"] = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "<EMAIL REDACTED>", p["text"])
        if not out.exists():
            write_once(out, json.dumps({"persona": P, "transcript": str(t.path), "tools_sent_to_api": t.request_tools,
                                        "pieces": pieces}, indent=2, ensure_ascii=False))
        kinds = sorted({m for p in pieces for m in p["markers"]})
        print(f"  [INFO] {len(pieces)} pieces of added context; kinds: {kinds or 'none'}")
    print(f"Recall checks for {d} (holding {entry} -> {exit_}):")
    for name, ok, detail in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" -- {detail}" if detail else ""))
    ok = all(c[1] for c in checks)
    print("ALL PASS" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("prepare", "call", "check"):
        sys.exit(__doc__)
    cmd, d = sys.argv[1], sys.argv[2]
    if cmd == "prepare":
        prepare(d)
    else:
        sys.exit(call(d) if cmd == "call" else check(d))
