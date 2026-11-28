"""Live agent: a manual Claude tool-use loop over klasora.agent.tools.

A manual loop (rather than the SDK tool runner) lets us cap tool rounds per question, capture every
tool call for the "show working" panel, and record transcripts for offline replay.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

import anthropic

from klasora.agent.numcheck import check_numbers
from klasora.agent.prompts import SYSTEM_PROMPT
from klasora.agent.tools import TOOL_DEFINITIONS, ToolContext, ToolError, execute_tool

DEFAULT_MODEL = "claude-sonnet-5-5"
MAX_TOOL_ROUNDS = 6
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class AgentUnavailable(RuntimeError):
    """Live mode cannot run (no key, network, auth, rate limit). The UI falls back to offline mode."""


@dataclass
class ToolCall:
    name: str
    input: dict
    output: dict
    is_error: bool = False


@dataclass
class AgentTurn:
    question: str
    final_text: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    stop_reason: str | None = None
    model: str | None = None
    unmatched_numbers: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    mode: str = "live"


def make_client() -> anthropic.Anthropic:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise AgentUnavailable("No ANTHROPIC_API_KEY set.")
    return anthropic.Anthropic(timeout=90.0, max_retries=2)


def _call(client: anthropic.Anthropic, model: str, messages: list):
    try:
        return client.beta.messages.create(
            model=model,
            max_tokens=16000,
            system=SYSTEM_PROMPT,
            tools=TOOL_DEFINITIONS,
            messages=messages,
            output_config={"effort": "medium"},
            betas=[FALLBACK_BETA],
            fallbacks="default",
        )
    except anthropic.AuthenticationError as e:
        raise AgentUnavailable("The API key was rejected.") from e
    except anthropic.PermissionDeniedError as e:
        raise AgentUnavailable("The API key lacks permission for this model.") from e
    except anthropic.NotFoundError as e:
        raise AgentUnavailable(f"Model '{model}' not found.") from e
    except anthropic.RateLimitError as e:
        raise AgentUnavailable("Rate limited by the API. Try again shortly or use offline mode.") from e
    except anthropic.APIStatusError as e:
        raise AgentUnavailable(f"API error {e.status_code}.") from e
    except anthropic.APIConnectionError as e:
        raise AgentUnavailable("Could not reach the API (network).") from e


def run_agent(question: str, history: list, ctx: ToolContext, *, client: anthropic.Anthropic | None = None,
              model: str | None = None, on_tool_call=None) -> tuple[AgentTurn, list]:
    """Answer one question. `history` is the prior messages list (returned from earlier calls).

    Returns the turn and the updated messages list to pass back next time.
    """
    client = client or make_client()
    model = model or os.environ.get("KLASORA_MODEL", DEFAULT_MODEL)
    messages = list(history) + [{"role": "user", "content": question}]
    turn = AgentTurn(question=question, final_text="", model=model)

    for _ in range(MAX_TOOL_ROUNDS + 1):
        resp = _call(client, model, messages)
        messages.append({"role": "assistant", "content": resp.content})
        turn.stop_reason = resp.stop_reason
        turn.model = getattr(resp, "model", model)

        if resp.stop_reason == "refusal":
            turn.final_text = "I can't help with that request. I can answer questions about education gaps and resource allocation."
            break
        if resp.stop_reason == "pause_turn":
            continue

        tool_uses = [b for b in resp.content if b.type == "tool_use"]
        texts = [b.text for b in resp.content if b.type == "text"]
        if not tool_uses:
            turn.final_text = "\n\n".join(texts).strip()
            if resp.stop_reason == "max_tokens":
                turn.notes.append("The answer was cut off at the length limit.")
            break

        if len(turn.tool_calls) >= MAX_TOOL_ROUNDS * 3:
            turn.final_text = "\n\n".join(texts).strip() or "I stopped after too many tool calls."
            turn.notes.append("Stopped: tool-call limit reached.")
            break

        results = []
        for tu in tool_uses:
            tool_input = tu.input if isinstance(tu.input, dict) else json.loads(tu.input)
            try:
                output = execute_tool(tu.name, tool_input, ctx)
                call = ToolCall(tu.name, tool_input, output)
            except ToolError as e:
                call = ToolCall(tu.name, tool_input, {"error": str(e)}, is_error=True)
            turn.tool_calls.append(call)
            if on_tool_call:
                on_tool_call(call)
            results.append({"type": "tool_result", "tool_use_id": tu.id,
                            "content": json.dumps(call.output, default=str), "is_error": call.is_error})
        messages.append({"role": "user", "content": results})
    else:
        turn.final_text = turn.final_text or "I stopped after the maximum number of tool rounds."
        turn.notes.append("Stopped: tool-round limit reached.")

    turn.unmatched_numbers = check_numbers(turn.final_text, [c.output for c in turn.tool_calls])
    return turn, messages
