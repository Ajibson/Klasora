"""Offline demo mode: replay recorded agent sessions with tool calls RE-EXECUTED against the current code.

The recorded narrative text is shown as recorded (and labelled as such); every tool output shown is
recomputed now, and we flag the replay as stale if any recomputed output differs from the recording.
"""

from __future__ import annotations

import difflib
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from klasora.agent.loop import AgentTurn, ToolCall
from klasora.agent.numcheck import check_numbers
from klasora.agent.tools import ToolContext, ToolError, execute_tool
from klasora.config import DEMO_CACHE_DIR


def _canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, default=str)


def load_cache(cache_dir: Path = DEMO_CACHE_DIR) -> list[dict]:
    if not cache_dir.exists():
        return []
    entries = []
    for p in sorted(cache_dir.glob("*.json")):
        entries.append(json.loads(p.read_text()))
    return entries


def save_entry(turn: AgentTurn, entry_id: str, label: str, level: str, cache_dir: Path = DEMO_CACHE_DIR) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    entry = {
        "id": entry_id,
        "label": label,
        "question": turn.question,
        "final_text": turn.final_text,
        "tool_calls": [asdict(c) for c in turn.tool_calls],
        "model": turn.model,
        "level": level,
        "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    path = cache_dir / f"{entry_id}.json"
    path.write_text(json.dumps(entry, indent=2, default=str))
    return path


def match_question(question: str, entries: list[dict], cutoff: float = 0.75) -> dict | None:
    q = question.strip().lower()
    best, score = None, 0.0
    for e in entries:
        s = difflib.SequenceMatcher(None, q, e["question"].strip().lower()).ratio()
        if s > score:
            best, score = e, s
    return best if score >= cutoff else None


def replay(entry: dict, ctx: ToolContext | None = None) -> AgentTurn:
    ctx = ctx or ToolContext(level=entry.get("level", "state"))
    calls, stale = [], []
    for rec in entry["tool_calls"]:
        try:
            out = execute_tool(rec["name"], rec["input"], ctx)
            err = False
        except ToolError as e:
            out, err = {"error": str(e)}, True
        if _canon(out) != _canon(rec["output"]):
            stale.append(rec["name"])
        calls.append(ToolCall(rec["name"], rec["input"], out, err))
    turn = AgentTurn(question=entry["question"], final_text=entry["final_text"], tool_calls=calls,
                     stop_reason="end_turn", model=entry.get("model"), mode="offline")
    turn.notes.append(f"Offline demo: answer text recorded {entry.get('recorded_at', '?')} with {entry.get('model')}; "
                      "tool outputs below were recomputed just now.")
    if stale:
        turn.notes.append("Warning: recomputed outputs differ from the recording for "
                          f"{sorted(set(stale))}. The recorded text may be out of date; re-record the demo cache.")
    turn.unmatched_numbers = check_numbers(turn.final_text, [c.output for c in calls])
    return turn
