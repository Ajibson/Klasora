import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.agent_mode import MAX_LIVE_CALLS, export_key_to_env, resolve_mode  # noqa: E402
from components.common import current_level  # noqa: E402
from components.maps import choropleth  # noqa: E402
from components.ui import chip, grid, kpi, modelled_chip, num, page_header, ratio, verified_chip  # noqa: E402

from klasora.agent.loop import AgentUnavailable, run_agent  # noqa: E402
from klasora.agent.replay import load_cache, match_question, replay  # noqa: E402
from klasora.agent.tools import ToolContext  # noqa: E402
from klasora.optimiser.scenarios import get_scenario  # noqa: E402

level = current_level()
mode = resolve_mode()
mode_chip = (chip(f"Live AI · {st.session_state.get('live_calls', 0)}/{MAX_LIVE_CALLS} questions", "ok", "bolt")
             if mode == "live" else chip("Offline demo: recorded answers, live tool outputs", "syn", "play_circle"))
page_header("Ask Klasora", [verified_chip(), mode_chip] + ([modelled_chip()] if level == "lga" else []),
            "Ask a planning question in plain English. Klasora answers by running the optimiser and data tools. "
            "Numbers come from the verified optimiser, not from the language model.")

cache = [e for e in load_cache() if e.get("level") == level]
ctx = ToolContext(level=level)
state = st.session_state.setdefault("chat", {"turns": [], "messages": [], "level": level})
if state["level"] != level:
    state.update(turns=[], messages=[], level=level)


def summarise(call) -> str:
    """One-line 'Out:' summary of a tool result for the trace."""
    o = call.output
    if call.is_error:
        return f"error · {o.get('error', '')}"
    if call.name == "run_scenario":
        m = o["metrics"]
        return (f"{num(m['places_created'])} places · {num(m['learners_to_target'])} learners to 35:1 · "
                f"₦{m['cost_total'] / 1000:,.1f}B · {o['scenario_id']}")
    if call.name == "get_gap_summary":
        return f"{len(o['rows'])} units ranked by {o['metric']} · top: {o['rows'][0]['unit_name']}"
    if call.name == "get_unit_profile":
        return f"{o['unit_name']} · ratio {ratio(o['derived']['ltr'])}"
    if call.name in ("compare_scenarios", "compare_to_baselines"):
        return f"{len(o.get('scenarios', o.get('comparison', [])))} rows compared"
    return f"{len(json.dumps(o))} bytes"


def render_turn(turn, idx: int) -> None:
    with st.chat_message("user"):
        st.write(turn.question)
    with st.chat_message("assistant", avatar=":material/auto_awesome:"):
        st.markdown(turn.final_text or "_No answer._")
        for note in turn.notes:
            st.caption(f"ℹ️ {note}")
        if turn.unmatched_numbers:
            st.warning("Check these figures: they match no tool output: " + ", ".join(turn.unmatched_numbers))
        if turn.tool_calls:
            with st.expander(f"How I got this · {len(turn.tool_calls)} tool call"
                             f"{'s' if len(turn.tool_calls) != 1 else ''}", icon=":material/terminal:"):
                st.html('<div class="k-trace">' + "".join(
                    f"<div style='margin-bottom:10px'><b>{i:02d} · {html.escape(c.name)}</b><br>"
                    f"In: {html.escape(json.dumps(c.input))}<br>Out: {html.escape(summarise(c))}</div>"
                    for i, c in enumerate(turn.tool_calls, start=1)) + "</div>")
                if st.toggle("Show raw tool outputs", key=f"raw_{idx}"):
                    for c in turn.tool_calls:
                        st.json(c.output, expanded=False)


chat_col, live_col = st.columns([1.35, 1], gap="large")
with chat_col:
    for i, t in enumerate(state["turns"]):
        render_turn(t, i)
    question = None
    if cache:
        st.caption("Suggested questions")
        qcols = st.columns(2)
        for i, e in enumerate(cache):
            if qcols[i % 2].button(e["label"], key=f"ask_q_{e['id']}", width="stretch"):
                question = e["question"]
    elif mode == "offline":
        st.info("No recorded demo questions for this geography yet.")
    typed = st.chat_input("Ask a follow-up question in plain English…")
    question = typed or question

    if question:
        turn = None
        if mode == "live":
            export_key_to_env()
            try:
                with st.status("Running the optimiser and data tools…", expanded=False) as status:
                    turn, state["messages"] = run_agent(question, state["messages"], ctx,
                                                        on_tool_call=lambda c: status.write(f"Ran `{c.name}`"))
                st.session_state["live_calls"] = st.session_state.get("live_calls", 0) + 1
            except AgentUnavailable as e:
                st.warning(f"Live mode unavailable ({e}). Falling back to the offline demo.")
        if turn is None:
            entry = match_question(question, cache)
            if entry:
                turn = replay(entry, ctx)
            else:
                st.warning("Offline mode replays the suggested questions only. Live AI mode is needed for new ones.")
        if turn is not None:
            state["turns"].append(turn)
            st.rerun()
    if state["turns"] and st.button("Clear conversation", icon=":material/delete:"):
        state.update(turns=[], messages=[])
        st.rerun()

with live_col:
    # Keep this panel fixed in view while the conversation column scrolls (sticky column; scoped by the marker).
    st.html("""<span class="k-live-anchor"></span><style>
div[data-testid="stHorizontalBlock"]:has(.k-live-anchor) { align-items: flex-start; }
div[data-testid="stColumn"]:has(.k-live-anchor) {
  position: sticky; top: 4.2rem; align-self: flex-start; z-index: 2;
  max-height: calc(100vh - 5.5rem); overflow-y: auto; overscroll-behavior: contain;
}
@media (max-width: 640px) {  /* stacked columns on phones: no sticky */
  div[data-testid="stColumn"]:has(.k-live-anchor) { position: static; max-height: none; overflow: visible; }
}
</style>""")
    st.markdown("#### Live allocation results")
    last = next((c for t in reversed(state["turns"]) for c in reversed(t.tool_calls)
                 if c.name == "run_scenario" and not c.is_error), None)
    if last is None:
        st.html('<div class="k-card" style="color:var(--k-muted)">Ask an allocation question (for example, '
                '"Where should 13,000 classrooms go?") and the optimiser\'s result appears here.</div>')
    else:
        res = get_scenario(last.output["scenario_id"])
        a, m = res.allocation, res.metrics
        d = a.assign(places_show=a["places"], add=a["new_classrooms"].map(num) + " classrooms · "
                     + a["new_teachers"].map(num) + " teachers")
        st.plotly_chart(choropleth(d, "places_show", res.inputs.level, "Places for out-of-school children", height=360, amount=True,
                                   hover_cols={"add": "Klasora adds"}), width="stretch",
                        config={"displayModeBar": False})
        grid([kpi("Places for out-of-school children", num(m["places_created"]), "school", small=True, glow=True),
              kpi("Learners per teacher", f"{m['ltr_before']:.1f} → {m['ltr_after']:.1f}", "groups", small=True)],
             cols=2)
        st.caption(f"Scenario `{res.scenario_id}` · {num(m['new_classrooms'])} classrooms · "
                   f"{num(m['new_teachers'])} teachers · {num(m['teachers_redeployed'])} redeployed")
