"""Repair before build: classrooms in bad condition (UBEC 2022) can be repaired from a reserved budget.
Repairs make pupils already in those rooms safer; they never add places."""

import pytest

from klasora.agent.tools import ToolContext, execute_tool
from klasora.data import load_units
from klasora.model.condition import repair_ledger, same_money, with_condition
from klasora.optimiser.scenarios import ScenarioInput, run_scenario

BASE = dict(level="state", budget_ngn_million=500_000, max_classrooms=13_000, max_new_teachers=194_876)


def test_ledger_matches_ubec_totals():
    led = repair_ledger("state")
    assert led["classrooms_bad"] == 195_183 and led["classrooms_total"] == 408_194
    assert led["replacement_cost_avoided"] == pytest.approx(led["replace_cost"] - led["repair_cost"])


@pytest.mark.parametrize("level", ["state", "jss", "lga"])
def test_condition_counts_never_exceed_classrooms(level):
    u = with_condition(load_units(level), level)
    assert (u["classrooms_bad"] <= u["classrooms"]).all() and (u["classrooms_bad"] >= 0).all()


def test_lga_bad_classrooms_preserve_state_totals():
    lga = with_condition(load_units("lga"), "lga").groupby("state_name")["classrooms_bad"].sum()
    st = load_units("state").set_index("unit_name")
    expected = (st["classrooms_bad"] * lga.index.map(
        lambda s: load_units("lga").query("state_name == @s")["classrooms"].sum()) / st["classrooms"]).round()
    assert (lga - expected.reindex(lga.index)).abs().max() <= 1


def test_zero_repair_budget_keeps_scenario_id_and_results():
    a = ScenarioInput(**BASE)
    assert "repair_budget_ngn_million" not in a.as_dict()
    assert run_scenario(a).metrics["classrooms_repaired"] == 0


def test_repairs_use_their_budget_and_add_no_places():
    plain = run_scenario(ScenarioInput(**BASE)).metrics
    rep = run_scenario(ScenarioInput(**{**BASE, "budget_ngn_million": 600_000},
                                     repair_budget_ngn_million=100_000)).metrics
    assert rep["cost_repair"] <= 100_000 + 1e-6 and rep["classrooms_repaired"] > 0
    assert rep["learners_made_safe"] > 0 and rep["replacement_cost_avoided"] > 0
    assert rep["places_created"] == pytest.approx(plain["places_created"], rel=1e-3)  # same main budget, same places


def test_repair_budget_cannot_exceed_total():
    with pytest.raises(ValueError):
        run_scenario(ScenarioInput(**{**BASE, "budget_ngn_million": 50_000}, repair_budget_ngn_million=60_000))


def test_same_money_arithmetic():
    sm = same_money(107_900)
    assert sm["new_classrooms"] == 13_000 and sm["repaired"] == 35_966
    assert sm["ratio"] == pytest.approx(8.3 / 3.0)


def test_agent_tool_reports_repairs_only_when_requested():
    ctx = ToolContext(level="state")
    plain = execute_tool("run_scenario", {"budget_ngn_million": 500_000, "preset": "hope_edu_staffed"}, ctx)
    assert "classrooms_repaired" not in plain["metrics"] and "top_repairs" not in plain
    rep = execute_tool("run_scenario", {"budget_ngn_million": 600_000, "preset": "repair_before_build"}, ctx)
    assert rep["metrics"]["classrooms_repaired"] > 0 and rep["top_repairs"]
