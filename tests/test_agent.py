import json
from types import SimpleNamespace

import pytest

from klasora.agent.loop import run_agent
from klasora.agent.numcheck import check_numbers
from klasora.agent.replay import load_cache, match_question, replay, save_entry
from klasora.agent.tools import TOOL_DEFINITIONS, ToolContext, ToolError, execute_tool

CTX = ToolContext(level="fixture")


def test_every_tool_runs_on_fixture():
    s = execute_tool("get_gap_summary", {"metric": "oos", "top_n": 3}, CTX)
    assert len(s["rows"]) == 3 and s["rows"][0]["oos"] >= s["rows"][1]["oos"]
    p = execute_tool("get_unit_profile", {"unit": "Fixture LGA A1"}, CTX)
    assert p["fields"]["oos"]["source"].startswith("fixture:")
    a = execute_tool("run_scenario", {"budget_ngn_million": 2000, "max_classrooms": 100, "max_new_teachers": 200}, CTX)
    b = execute_tool("run_scenario", {"budget_ngn_million": 2000, "max_classrooms": 100, "max_new_teachers": 0}, CTX)
    c = execute_tool("compare_scenarios", {"scenario_ids": [a["scenario_id"], b["scenario_id"]]}, CTX)
    assert len(c["scenarios"]) == 2
    d = execute_tool("compare_to_baselines", {"scenario_id": a["scenario_id"]}, CTX)
    assert len(d["comparison"]) == 4
    e = execute_tool("explain_assumptions", {}, CTX)
    assert {p["status"] for p in e["parameters"]} <= {"SOURCED", "TO_VERIFY", "ASSUMPTION"}
    json.dumps([s, p, a, c, d, e])  # all JSON-serialisable
    assert {t["name"] for t in TOOL_DEFINITIONS} == {"get_gap_summary", "get_unit_profile", "run_scenario",
                                                     "compare_scenarios", "compare_to_baselines", "explain_assumptions",
                                                     "plan_sustainability_rollout", "retention_risk_ranking",
                                                     "global_benchmark"}


def test_bad_tool_input_raises_tool_error():
    with pytest.raises(ToolError):
        execute_tool("get_gap_summary", {"metric": "nonsense"}, CTX)
    with pytest.raises(ToolError):
        execute_tool("get_gap_summary", {"metric": "oos", "bogus": 1}, CTX)
    with pytest.raises(ToolError):
        execute_tool("compare_to_baselines", {"scenario_id": "sc_missing"}, CTX)
    with pytest.raises(ToolError):
        execute_tool("get_unit_profile", {"unit": "Fixture"}, CTX)  # ambiguous


def test_numcheck():
    outputs = [{"places_created": 12000.0, "cost_total": 1400.0, "ltr_after": 41.27}]
    assert check_numbers("Klasora creates 12,000 places for ₦1.4 billion; ratio falls to 41.3.", outputs) == []
    assert check_numbers("About 12k places.", outputs) == []
    assert check_numbers("This reaches 95,000 children.", outputs) == ["95,000"]


# --- fake Claude client ----------------------------------------------------------

def _tool_use(id_, name, inp):
    return SimpleNamespace(type="tool_use", id=id_, name=name, input=inp)


def _text(t):
    return SimpleNamespace(type="text", text=t)


class FakeClient:
    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.calls.append({**kw, "messages": list(kw["messages"])})  # snapshot: the loop appends later
        return self._responses.pop(0)


def test_loop_executes_tools_and_checks_numbers():
    gap = execute_tool("get_gap_summary", {"metric": "oos", "top_n": 1}, CTX)
    top = gap["rows"][0]
    client = FakeClient([
        SimpleNamespace(stop_reason="tool_use", model="fake",
                        content=[_tool_use("t1", "get_gap_summary", {"metric": "oos", "top_n": 1})]),
        SimpleNamespace(stop_reason="end_turn", model="fake",
                        content=[_text(f"{top['unit_name']} has {top['oos']:,} out-of-school children, not 77,777.")]),
    ])
    turn, messages = run_agent("Where are most out-of-school children?", [], CTX, client=client, model="fake")
    assert [c.name for c in turn.tool_calls] == ["get_gap_summary"]
    assert turn.unmatched_numbers == ["77,777"]
    assert messages[-1]["role"] == "assistant"
    sent = client.calls[1]["messages"][-1]["content"][0]
    assert sent["type"] == "tool_result" and sent["tool_use_id"] == "t1"
    assert client.calls[0]["fallbacks"] == "default"


def test_loop_returns_tool_errors_to_model():
    client = FakeClient([
        SimpleNamespace(stop_reason="tool_use", model="fake",
                        content=[_tool_use("t1", "get_unit_profile", {"unit": "Atlantis"})]),
        SimpleNamespace(stop_reason="end_turn", model="fake", content=[_text("I could not find Atlantis.")]),
    ])
    turn, _ = run_agent("Profile Atlantis", [], CTX, client=client, model="fake")
    assert turn.tool_calls[0].is_error
    assert client.calls[1]["messages"][-1]["content"][0]["is_error"] is True


def test_replay_roundtrip(tmp_path):
    client = FakeClient([
        SimpleNamespace(stop_reason="tool_use", model="fake",
                        content=[_tool_use("t1", "run_scenario", {"budget_ngn_million": 1000, "max_classrooms": 50})]),
        SimpleNamespace(stop_reason="end_turn", model="fake", content=[_text("Done.")]),
    ])
    turn, _ = run_agent("Where should 50 classrooms go?", [], CTX, client=client, model="fake")
    save_entry(turn, "q_test", "Test", "fixture", cache_dir=tmp_path)
    entries = load_cache(tmp_path)
    assert match_question("where should 50 classrooms go", entries)["id"] == "q_test"
    assert match_question("something unrelated entirely", entries) is None
    r = replay(entries[0], CTX)
    assert r.mode == "offline" and not any("differ" in n for n in r.notes)
    # Tamper with the recording: replay must flag it as stale
    entries[0]["tool_calls"][0]["output"]["metrics"]["places_created"] = -1
    assert any("differ" in n for n in replay(entries[0], CTX).notes)
