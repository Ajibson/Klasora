import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/ (for `components`)

import json

import streamlit as st
from components.agent_mode import MAX_LIVE_CALLS, export_key_to_env, resolve_mode
from components.common import page

from klasora.agent.loop import AgentUnavailable, run_agent
from klasora.agent.replay import load_cache, match_question, replay
from klasora.agent.tools import ToolContext

level = page("Ask Klasora", "💬")
st.header("Ask Klasora")
st.write("Ask a planning question in plain English. Klasora answers by running the optimiser and data tools, and "
         "shows every step of its working, so each number can be traced.")

mode = resolve_mode()
cache = [e for e in load_cache() if e.get("level") == level]
ctx = ToolContext(level=level)

if mode == "live":
    st.success(f"Live AI mode · {st.session_state.get('live_calls', 0)}/{MAX_LIVE_CALLS} questions used this session",
               icon="🟢")
else:
    st.info("**Offline demo mode.** Pick a question below to replay a recorded session. The answer text was "
            "recorded earlier; every tool output is recomputed live from the current data.", icon="📼")

state = st.session_state.setdefault("chat", {"turns": [], "messages": [], "level": level})
if state["level"] != level:
    state.update(turns=[], messages=[], level=level)


def render_turn(turn) -> None:
    with st.chat_message("user"):
        st.write(turn.question)
    with st.chat_message("assistant", avatar="💡"):
        st.markdown(turn.final_text or "_No answer._")
        for note in turn.notes:
            st.caption(f"ℹ️ {note}")
        if turn.unmatched_numbers:
            st.warning("Check these figures: they do not match any tool output in this answer: "
                       + ", ".join(turn.unmatched_numbers))
        if turn.tool_calls:
            with st.expander(f"🔍 Show working ({len(turn.tool_calls)} tool call"
                             f"{'s' if len(turn.tool_calls) != 1 else ''})"):
                for i, c in enumerate(turn.tool_calls, 1):
                    st.markdown(f"**{i}. `{c.name}`**" + (" ❌ error" if c.is_error else ""))
                    st.code(json.dumps(c.input, indent=2), language="json")
                    st.json(c.output, expanded=False)


for t in state["turns"]:
    render_turn(t)

# Suggested questions (always shown; in offline mode they are the replayable set)
question = None
if cache:
    st.caption("Try one of these:")
    cols = st.columns(min(3, len(cache)))
    for i, e in enumerate(cache):
        if cols[i % len(cols)].button(e["label"], key=f"q_{e['id']}", width="stretch"):
            question = e["question"]
elif mode == "offline":
    st.warning("No recorded demo sessions for this data level yet.")

typed = st.chat_input("e.g. Where should 13,000 new classrooms go to reach the most out-of-school children?")
question = typed or question

if question:
    turn = None
    if mode == "live":
        export_key_to_env()
        try:
            with st.status("Thinking and running tools…", expanded=False) as status:
                turn, state["messages"] = run_agent(
                    question, state["messages"], ctx,
                    on_tool_call=lambda c: status.write(f"Ran `{c.name}`"))
            st.session_state["live_calls"] = st.session_state.get("live_calls", 0) + 1
        except AgentUnavailable as e:
            st.warning(f"Live mode unavailable ({e}). Falling back to offline demo.")
    if turn is None:
        entry = match_question(question, cache)
        if entry:
            turn = replay(entry, ctx)
        else:
            st.warning("Offline mode can only replay the suggested questions. Live AI mode is needed for new questions.")
    if turn is not None:
        state["turns"].append(turn)
        st.rerun()

if state["turns"] and st.button("Clear conversation"):
    state.update(turns=[], messages=[])
    st.rerun()
