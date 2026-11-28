"""Retention, gender, learning, flood and sustainability layers."""

import pandas as pd
import pytest

from klasora.agent.tools import ToolContext, ToolError, execute_tool
from klasora.data import load_units
from klasora.optimiser.scenarios import ScenarioInput, run_scenario
from klasora.sustainability import SustainInput, allocate, priority_table


def test_extended_columns_match_printed_ubec_totals():
    s = load_units("state")
    assert s["jss_enrol"].sum() == 5_683_514          # UBEC 2022 T1.4 national row
    assert s["jss_teachers"].sum() == 192_904         # T6.16
    assert s["jss_classrooms"].sum() == 88_380        # T3.3
    assert s["p6_completed_2021"].sum() == 2_439_608  # T5.1
    assert s["jss1_enrol_2022"].sum() == 2_036_143    # T4.8
    assert s["pop_12_14"].sum() == 16_246_633         # T1.3


def test_flood_totals_match_nihsa_announcement():
    s = load_units("state")
    assert s["high_risk_lgas_n"].sum() == 266         # "266 LGAs in 33 states + FCT"
    assert (s["high_risk_lgas_n"] > 0).sum() == 34


def test_mics_cross_checks():
    s = load_units("state").set_index("unit_name")
    assert set(s.index[s["jss_oos_rate_pct"] > 50]) == {"Bauchi", "Borno", "Gombe", "Jigawa", "Kebbi", "Yobe", "Zamfara"}
    assert s.loc["Anambra", "primary_completion_pct"] == 99 and s.loc["Bauchi", "primary_completion_pct"] == 30
    assert abs(s["jss_oos"].sum() / 3_917_000 - 1) < 0.03   # MICS published national JSS-age OOS


def test_jss_level_runs_without_redeployment():
    r = run_scenario(ScenarioInput(level="jss", budget_ngn_million=200_000, max_classrooms=10_000,
                                   max_new_teachers=10_000, redeploy=True))
    assert r.metrics["teachers_redeployed"] == 0 and r.metrics["places_created"] > 0
    assert len(r.allocation) == 37


def test_learning_weight_shifts_places_to_low_learning_states():
    base = run_scenario(ScenarioInput("state", 300_000, 13_000, 50_000, overrides={"quality_weight": 0.0}))
    lw = run_scenario(ScenarioInput("state", 300_000, 13_000, 50_000,
                                    overrides={"quality_weight": 0.0, "learning_weight": 2.0}))
    s = load_units("state").set_index("unit_id")["learning_gap"]

    def avg_gap(res):
        a = res.allocation.set_index("unit_id")
        return float((a["places"] * s).sum() / a["places"].sum())
    assert avg_gap(lw) >= avg_gap(base) - 1e-9


def test_sustainability_allocation_respects_budget_and_caps():
    t, m = allocate(SustainInput(budget_ngn_million=2_000))
    assert m["cost_total"] <= 2_000 + 1e-9
    assert (t["kits"] <= t["kit_cap"]).all()
    # greedy order: no lower-priority state gets kits while a higher-priority one is below its cap
    funded = t[t["kits"] > 0]
    assert (t.loc[: funded.index.max() - 1, "kits"] == t.loc[: funded.index.max() - 1, "kit_cap"]).all()
    assert m["priority_weighted_reach"] >= m["priority_weighted_reach_proportional"]
    with pytest.raises(ValueError):
        priority_table(0, 0, 0)


def test_new_tool_metrics_state_only():
    r = execute_tool("get_gap_summary", {"metric": "completion_drop", "top_n": 1}, ToolContext("state"))
    assert r["rows"][0]["unit_name"] == "Katsina"
    with pytest.raises(ToolError, match="state level"):
        execute_tool("get_gap_summary", {"metric": "reading"}, ToolContext("lga"))
