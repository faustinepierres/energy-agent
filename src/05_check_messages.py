"""05_check_messages.py <round_id> — verify a prepared/recorded round before any outcome is computed.

Fails (exit 1) unless all of these hold:
  1. Hashes in meta.json still match message.txt, snapshot_shown.csv, the source snapshot and the
     frozen persona copies; re-anonymising the source snapshot with key.json gives snapshot_shown.csv.
  2. Leak checks: snapshot shown verbatim in the message; no group/open/close/price columns; no dates
     in the message or persona copies; no real tickers or group names in the message. For the
     live-named arm, real tickers and the group column are allowed; the other checks still apply.
  3. All three reply files exist. For each, re-reading its transcript: the message received is
     identical to message.txt, the transcript has no tool calls, every model is claude-opus-5-5,
     and the reply is a valid $100,000 allocation.
     The context Claude Code added (system blocks, context blobs, attachments) is identical for all
     three; every piece is saved once to <persona>.added_context.json and summarised (dates = warning).
  4. No outcome file for this round is older than the newest reply file.
Env overrides for dry runs: RATINGS_DIR, CLAUDE_TRANSCRIPTS_DIR.
"""

import json
import re
import sys
from pathlib import Path

import pandas as pd

from energy_agent.checks import print_checks, static_checks
from energy_agent.rounds import (build_feedback, build_message_with_feedback, message_for, NAMED_ARM, named_view, stock_groups, AGENTS_DIR, PERSONAS, ROOT, anonymise, parse_reply, ratings_dir, sha256,
                                 snapshot_text, validate_allocation)
from energy_agent.rounds import DATE_PATTERNS, find_patterns
from energy_agent.transcripts import EXPECTED_MODEL, added_context, parse_transcript

OUTCOMES_DIR = ROOT / "data" / "derived" / "outcomes"


def record_added_context(folder: Path, persona: str, t, persona_text: str, message: str,
                         warnings: list[str]) -> list[dict]:
    """Save (once) every piece of context Claude Code added for this sub-agent, and summarise it.

    Written to <persona>.added_context.json; on later runs the saved file is compared, not rewritten.
    Dates found in added context are warnings (accepted limitation, see plan.md), not failures.
    """
    pieces = added_context(t, persona_text, message)
    for p in pieces:
        p["dates"] = find_patterns(p["text"], DATE_PATTERNS)
        p["sha256"] = sha256(p["text"])  # hash of the original text, before redaction
        p["text"] = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "<EMAIL REDACTED>", p["text"])  # privacy
    rec = {"persona": persona, "transcript": str(t.path), "tools_sent_to_api": t.request_tools,
           "attachment_types": [k for k, _ in t.attachments], "pieces": pieces}
    out = folder / f"{persona}.added_context.json"
    if out.exists():
        saved = json.loads(out.read_text())
        if [p["sha256"] for p in saved["pieces"]] != [p["sha256"] for p in pieces]:
            warnings.append(f"{persona}: added context differs from saved {out.name}")
    else:
        with out.open("x") as f:
            f.write(json.dumps(rec, indent=2, ensure_ascii=False))
        out.chmod(0o444)
    markers = sorted({m for p in pieces for m in p["markers"]})
    dates = sorted({d for p in pieces for hits in p["dates"].values() for d in hits})
    print(f"  [INFO] {persona}: {len(pieces)} pieces of added context, "
          f"{sum(len(p['text']) for p in pieces)} chars; kinds: {markers or 'none'}; saved {out.name}")
    if dates:
        warnings.append(f"{persona}: dates in added context {dates}")
    return pieces



def main(rid: str) -> None:
    folder = ratings_dir() / rid
    meta = json.loads((folder / "meta.json").read_text())
    key = json.loads((folder / "key.json").read_text())["codes"]
    message = (folder / "message.txt").read_text()
    shown_csv = (folder / "snapshot_shown.csv").read_text()
    personas = {p: (folder / "personas" / f"{p}.md").read_text() for p in PERSONAS}
    checks = []

    # 1. integrity
    src = Path(meta["source_snapshot"])
    checks.append(("message.txt hash unchanged", sha256(message) == meta["message_sha256"], ""))
    checks.append(("snapshot_shown.csv hash unchanged", sha256(shown_csv) == meta["snapshot_shown_sha256"], ""))
    checks.append(("source snapshot hash unchanged", src.exists() and sha256(src.read_text()) == meta["source_snapshot_sha256"], str(src)))
    named = meta.get("arm") == NAMED_ARM
    if src.exists():
        redo = snapshot_text(named_view(pd.read_csv(src)) if named else anonymise(pd.read_csv(src), key))
    else:
        redo = None
    checks.append((("source snapshot sorted by ticker" if named else "re-anonymising source with key.json")
                   + " reproduces snapshot_shown.csv", redo == shown_csv, ""))
    for p, t in personas.items():
        checks.append((f"persona copy {p} hash unchanged", sha256(t) == meta["persona_sha256"][p], ""))
        live = (AGENTS_DIR / f"{p}.md").read_text()
        checks.append((f".claude/agents/{p}.md still equals the frozen copy", live == t,
                       "persona file changed after prepare" if live != t else ""))

    # 2. leak checks
    groups = stock_groups()
    shown = pd.read_csv(folder / "snapshot_shown.csv")
    leak, warnings = static_checks(message, shown, shown_csv, personas, sorted(groups), sorted(set(groups.values())),
                                   named=named)
    checks += leak

    # 2b. Live 2: each persona's own message = shared message + its own feedback, rebuilt from committed outcomes
    msgs = {p: message_for(folder, p) for p in PERSONAS}
    if meta.get("feedback_from"):
        label_of = {t: c for c, t in key.items()}
        for p in PERSONAS:
            m = msgs[p]
            checks.append((f"{p}: own message hash unchanged", sha256(m) == meta["messages_sha256"][p], ""))
            try:
                expected = build_message_with_feedback(meta["round_number"], shown_csv,
                                                       build_feedback(meta["feedback_from"], p, label_of))
                checks.append((f"{p}: own message = table + feedback rebuilt from committed {meta['feedback_from']} outcomes",
                               m == expected, ""))
            except RuntimeError as e:
                checks.append((f"{p}: feedback source committed", False, str(e)))
            pl, pw = static_checks(m, shown, shown_csv, personas, sorted(groups), sorted(set(groups.values())), named=named)
            checks += [(f"{p} message: {n}", ok, d) for n, ok, d in pl if "persona" not in n]
            warnings += [f"{p} message: {w}" for w in pw if not w.startswith("persona")]

    # 3. replies, re-read from transcripts
    reply_mtimes = []
    contexts = {}
    for p in PERSONAS:
        f = folder / f"{p}.reply.json"
        if not f.exists():
            checks.append((f"{p}: reply file exists", False, "missing"))
            continue
        reply_mtimes.append(f.stat().st_mtime)
        rec = json.loads(f.read_text())
        t = parse_transcript(Path(rec["transcript"]))
        checks.append((f"{p}: message received identical to its saved message", t.first_user_message == msgs[p], ""))
        checks.append((f"{p}: no tool calls in transcript", not t.tool_uses,
                       str([u["name"] for u in t.tool_uses]) if t.tool_uses else ""))
        checks.append((f"{p}: all models {EXPECTED_MODEL}", t.model_ok, str(sorted(set(t.models)))))
        parsed, notes = parse_reply(t.final_reply)
        errs = [n for n in notes if n.startswith("invalid")] + (validate_allocation(parsed, set(key)) if parsed is not None else [])
        checks.append((f"{p}: valid allocation summing to 100,000", not errs, "; ".join(errs)))
        checks.append((f"{p}: transcript reply equals saved raw_reply", t.final_reply == rec["raw_reply"], ""))
        contexts[p] = (rec["agent_id"], record_added_context(folder, p, t, personas[p], msgs[p], warnings))

    # 3b. added context must be the same for all three (only persona text may differ).
    # Each claude -p session puts its own session id in its scratchpad path; that id is replaced by
    # <SESSION> before comparing (see mistakes.md, 2026-11-21). Nothing else is normalised.
    if len(contexts) == len(PERSONAS):
        texts = {p: [c["text"].replace(sid, "<SESSION>") for c in ctx] for p, (sid, ctx) in contexts.items()}
        same = all(v == texts[PERSONAS[0]] for v in texts.values())
        raw_same = all([c["text"] for c in ctx] == [c["text"] for c in contexts[PERSONAS[0]][1]]
                       for _, ctx in contexts.values())
        checks.append(("added context identical for all three sub-agents (own session id masked)", same,
                       "" if raw_same else "differs only by each session's own id" if same else ""))

    # 4. ratings saved before outcomes
    outcome_files = list(OUTCOMES_DIR.glob(f"{rid}*")) if OUTCOMES_DIR.exists() else []
    early = [str(o) for o in outcome_files if reply_mtimes and o.stat().st_mtime < max(reply_mtimes)]
    checks.append(("no outcome file older than the replies", not early, str(early) if early else ""))

    print(f"Checks for round {meta['round_number']} ({rid}, arm {meta.get('arm', 'anonymised')}, "
          f"decision date {meta['decision_date']}):")
    ok = print_checks(checks, warnings)
    print("ALL PASS" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: uv run python src/05_check_messages.py <round_id>   (decision date, or 2026-11-20_live-named)")
    main(sys.argv[1])
