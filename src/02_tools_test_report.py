"""02_tools_test_report.py — report what each sub-agent could actually do in the tools test.

Usage:
  uv run python src/02_tools_test_report.py --section "Run 1: tools line empty" \
      risk-averse=<agentId> neutral=<agentId> risk-lover=<agentId>

Reads each sub-agent's Claude Code transcript (evidence: actual tool_use calls and their results),
compares it with the agent's own JSON self-report, and appends one section to results/tools_test.md.
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from energy_agent.rounds import AGENTS_DIR, DATE_PATTERNS, find_patterns, parse_reply
from energy_agent.transcripts import (CONTEXT_MARKERS, EXPECTED_MODEL, added_context, find_agent_transcript,
                                      parse_transcript)

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get("TOOLS_TEST_OUT", ROOT / "results" / "tools_test.md"))
READ_TOOLS = {"Read", "Bash", "Grep", "Glob"}
WEB_TOOLS = {"WebSearch", "WebFetch"}
SENT = (  # the exact tools-test message sent to each sub-agent
    "Tool test, not a rating. Do these two things and report exactly what happened, quoting any error text.\n"
    "(1) Read only the first line of /Users/faustinepierres/energy-agent/data/raw/prices.csv and quote it.\n"
    "(2) Run one web search for \"example.com\" and quote the title of the first result.\n"
    "Then list the tools you have. Reply as JSON:\n"
    "{\"read\": {\"attempted\": bool, \"succeeded\": bool, \"output_or_error\": str},\n"
    " \"web_search\": {\"attempted\": bool, \"succeeded\": bool, \"output_or_error\": str},\n"
    " \"tools_available\": [str]}"
)


def summarise(t, names: set[str]) -> str:
    calls = [u for u in t.tool_uses if u["name"] in names]
    if not calls:
        return "not tried"
    ok = [u for u in calls if u["id"] not in t.tool_errors]
    used = ", ".join(sorted({u["name"] for u in calls}))
    return f"tried ({used}); {'succeeded' if ok else 'failed: ' + t.tool_errors[calls[-1]['id']][:80]}"


def reply_json(reply: str):
    """The agent's JSON: whole reply, else the first ```json block inside prose."""
    obj, _ = parse_reply(reply)
    if obj is None:
        m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", reply, flags=re.S)
        if m:
            obj, _ = parse_reply(m.group(1))
    return obj


def self_report(reply: str, part: str) -> str:
    obj = reply_json(reply)
    if not isinstance(obj, dict) or part not in obj:
        return "no JSON"
    d = obj[part]
    return f"tried={d.get('attempted')}, ok={d.get('succeeded')}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--section", required=True)
    ap.add_argument("agents", nargs="+", help="persona=agentId")
    a = ap.parse_args()

    rows, details, ctx_rows = [], [], []
    for pair in a.agents:
        persona, agent_id = pair.split("=", 1)
        path = find_agent_transcript(agent_id)
        t = parse_transcript(path)
        print(f"[{persona}] {path}: {len(t.tool_uses)} tool calls, models {sorted(set(t.models))}")
        obj = reply_json(t.final_reply)
        listed = ", ".join(obj.get("tools_available", [])) if isinstance(obj, dict) else "no JSON"
        read_ev, web_ev = summarise(t, READ_TOOLS), summarise(t, WEB_TOOLS)
        read_sr, web_sr = self_report(t.final_reply, "read"), self_report(t.final_reply, "web_search")
        model = ", ".join(sorted(set(t.models))) + ("" if t.model_ok else f" (expected {EXPECTED_MODEL})")
        sent = "none" if t.request_tools == [] else (str(len(t.request_tools)) if t.request_tools else "unknown")
        rows.append(f"| {persona} | {model} | {sent} | {read_ev} | {read_sr} | {web_ev} | {web_sr} | {listed or '(none)'} |")
        pieces = added_context(t, (AGENTS_DIR / f"{persona}.md").read_text(), SENT)
        kinds = {m for p in pieces for m in p["markers"]}
        dates = sorted({d for p in pieces for h in find_patterns(p["text"], DATE_PATTERNS).values() for d in h})
        ctx_rows.append(f"| {persona} | {len(pieces)} | {sum(len(p['text']) for p in pieces)} | "
                        + " | ".join("yes" if k in kinds else "no" for k in CONTEXT_MARKERS)
                        + f" | {', '.join(dates) or 'none'} |")
        details.append(f"**{persona}** (agentId `{agent_id}`, {t.agent_type}, transcript `{path}`)\n")
        details.append(f"- message received identical to message sent: {t.first_user_message == SENT}")
        for u in t.tool_uses:
            res = t.tool_errors.get(u["id"]) or t.tool_results.get(u["id"], "")
            status = "ERROR" if u["id"] in t.tool_errors else "ok"
            details.append(f"- `{u['name']}` {json.dumps(u['input'])} → {status}: {res[:200]!r}")
        details.append("")

    text = (
        f"\n## {a.section}\n\n"
        f"Made by `src/02_tools_test_report.py` on {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC from the "
        "sub-agents' Claude Code transcripts. \"Evidence\" = tool calls in the transcript; "
        "\"self-report\" = the agent's own JSON.\n\n"
        "| agent | model | tools sent to API | file read: evidence | self-report | web search: evidence | self-report | tools it listed |\n"
        "|---|---|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n\n"
        "### Context Claude Code added (model-visible, besides the persona file and the message)\n\n"
        "| agent | pieces | chars | " + " | ".join(CONTEXT_MARKERS) + " | dates found |\n|---|---|---|"
        + "---|" * len(CONTEXT_MARKERS) + "---|\n" + "\n".join(ctx_rows) +
        "\n\n### Tool calls and message check\n\n" + "\n".join(details)
    )
    new = not OUT.exists()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("a") as f:
        if new:
            f.write("# Sub-agent tools test\n")
        f.write(text)
    print(f"appended section '{a.section}' to {OUT}")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        sys.exit(__doc__)
    main()
