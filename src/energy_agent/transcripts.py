"""Read Claude Code transcripts (JSONL) to get what a sub-agent actually received, did and used.

Claude Code writes each session to ~/.claude/projects/<project-slug>/<session-id>.jsonl.
Sub-agent runs are expected under <session-id>/subagents/agent-<agentId>.jsonl; the finder below
also falls back to scanning all transcripts for the agentId, so it works if the layout differs.
Set CLAUDE_TRANSCRIPTS_DIR to point somewhere else (used for dry runs).
"""

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_MODEL = "claude-opus-5-5"


def transcripts_dir() -> Path:
    if os.environ.get("CLAUDE_TRANSCRIPTS_DIR"):
        return Path(os.environ["CLAUDE_TRANSCRIPTS_DIR"])
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(ROOT))
    return Path.home() / ".claude" / "projects" / slug


def find_agent_transcript(agent_id: str) -> Path:
    """agent_id = a sub-agent's agentId, or a session id (a `claude -p --session-id` run)."""
    base = transcripts_dir()
    hits = sorted(base.rglob(f"agent-{agent_id}.jsonl")) or sorted(base.rglob(f"{agent_id}.jsonl"))
    if not hits:  # fallback: any jsonl whose lines carry this agentId
        needle = f'"agentId":"{agent_id}"'
        for p in base.rglob("*.jsonl"):
            with p.open() as f:
                if any(needle in line.replace(" ", "") for line in f):
                    hits.append(p)
    if len(hits) != 1:
        raise FileNotFoundError(f"expected 1 transcript for agent {agent_id} under {base}, found {len(hits)}: {hits}")
    return hits[0]


def _text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


@dataclass
class Transcript:
    path: Path
    first_user_message: str = ""
    final_reply: str = ""
    models: list[str] = field(default_factory=list)  # message.model of every assistant line
    requested_models: set[str] = field(default_factory=set)
    tool_uses: list[dict] = field(default_factory=list)  # {"name", "input", "id"}
    tool_errors: dict[str, str] = field(default_factory=dict)  # tool_use_id -> result text, if is_error
    tool_results: dict[str, str] = field(default_factory=dict)  # tool_use_id -> result text
    first_ts: str = ""
    last_ts: str = ""
    request_tools: list | None = None  # tools list actually sent to the API (api-request-shape)
    request_texts: list[str] = field(default_factory=list)  # model-visible system/context text (api-request-blob)
    agent_type: str = ""
    request_system: list[str] = field(default_factory=list)  # system blocks of the first API request
    request_blobs: list[tuple[str, str]] = field(default_factory=list)  # (role, text) context blobs sent
    attachments: list[tuple[str, str]] = field(default_factory=list)  # (attachment type, rendered text)

    @property
    def model_ok(self) -> bool:
        return bool(self.models) and set(self.models) == {EXPECTED_MODEL}


def parse_transcript(path: Path) -> Transcript:
    t = Transcript(path=path)
    with path.open() as f:
        lines = [json.loads(l) for l in f if l.strip()]
    for d in lines:
        ts = d.get("timestamp")
        if ts:
            t.first_ts = t.first_ts or ts
            t.last_ts = ts
        if d.get("requestedModel"):
            t.requested_models.add(d["requestedModel"])
        if d.get("type") == "api-request-shape" and t.request_tools is None:
            shape = d.get("shape") or {}
            t.request_tools = shape.get("tools")
            t.request_system = [b.get("text", "") for b in shape.get("system") or [] if isinstance(b, dict)]
        if d.get("type") == "api-request-blob":
            t.request_texts.append(json.dumps(d.get("message"), ensure_ascii=False))
            m = d.get("message") or {}
            t.request_blobs.append((m.get("role", "?"), _text(m.get("content"))))
        if d.get("type") == "attachment":
            att = d.get("attachment") or {}
            rendered = "".join(r.get("content", "") for r in d.get("rendered") or [] if isinstance(r, dict))
            t.attachments.append((att.get("type", "?"), rendered))
        if d.get("type") == "api-request" and not t.agent_type:
            t.agent_type = d.get("querySource", "")
            continue
        if d.get("type") not in ("user", "assistant"):
            continue
        msg = d.get("message") if isinstance(d.get("message"), dict) else {}
        content = msg.get("content")
        if d.get("type") == "user":
            if not t.first_user_message and _text(content):
                t.first_user_message = _text(content)
            if isinstance(content, list):
                for b in content:
                    if isinstance(b, dict) and b.get("type") == "tool_result":
                        res = b.get("content")
                        res = res if isinstance(res, str) else _text(res)
                        t.tool_results[b.get("tool_use_id", "")] = res
                        if b.get("is_error"):
                            t.tool_errors[b.get("tool_use_id", "")] = res
        elif d.get("type") == "assistant":
            if msg.get("model"):
                t.models.append(msg["model"])
            if isinstance(content, list):
                for b in content:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        t.tool_uses.append({"name": b.get("name"), "input": b.get("input"), "id": b.get("id")})
            if _text(content):
                t.final_reply = _text(content)
    return t


CONTEXT_MARKERS = {  # label -> text that identifies a known kind of added context
    "today's date": "Today's date is",
    "knowledge cutoff": "knowledge cutoff",
    "model identity": "You are powered by the model",
    "AGENTS.md / CLAUDE.md": "Codebase and user instructions",
    "git status": "git status",
    "working directory": "orking directory",
    "Claude Code identity": "You are Claude Code",
    "sub-agent notes": "Messages from the agent that launched you",
    "user email": "userEmail",
}


def persona_body(persona_file_text: str) -> str:
    """Persona file text without its YAML frontmatter."""
    parts = persona_file_text.split("---", 2)
    return parts[2].strip() if persona_file_text.startswith("---") and len(parts) == 3 else persona_file_text.strip()


def added_context(t: Transcript, persona_file_text: str, message: str) -> list[dict]:
    """Every model-visible piece of text other than the persona body and the round message.

    Sources: system blocks of the API request (persona body cut out), context blobs sent with the
    request, and rendered attachments. Each piece: source, text, markers matched.
    """
    body = persona_body(persona_file_text)
    pieces = []
    for i, s in enumerate(t.request_system):
        rest = s.replace(body, "").strip() if body else s.strip()
        if rest:
            pieces.append({"source": f"system block {i}", "text": rest})
    for i, (role, text) in enumerate(t.request_blobs):
        rest = text.replace(message, "").strip()
        if rest:
            pieces.append({"source": f"context blob {i} ({role})", "text": rest})
    for kind, text in t.attachments:
        if text.strip():
            pieces.append({"source": f"attachment {kind}", "text": text.strip()})
    for p in pieces:
        p["markers"] = [k for k, m in CONTEXT_MARKERS.items() if m.lower() in p["text"].lower()]
    return pieces
