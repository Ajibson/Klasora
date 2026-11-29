"""Retention, gender, learning, flood and sustainability layers."""

import pandas as pd
import pytest

from klasora.agent.tools import ToolContext, ToolError, execute_tool
from klasora.data import load_units
from klasora.optimiser.scenarios import ScenarioInput, run_scenario
from klasora.sustainability import Rollout, rollout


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


def test_sustainability_rollout_budget_waste_and_targeting():
    t, m = rollout(Rollout())
    tg = m["targeted"]
    assert tg["cost_ngn"] <= Rollout().budget_ngn + 1
    assert (t["learners_targeted"] <= t["cap"]).all()
    assert tg["states_reached"] <= 10
    # waste formula: books not printed = learners x books per learner x (cycles - 1)
    assert tg["textbooks_not_printed"] == pytest.approx(tg["learners_reached"] * 3 * 2)
    assert tg["paper_avoided_tonnes"] == pytest.approx(tg["textbooks_not_printed"] * 0.25 / 1000)
    assert m["targeting_gain"] > 0
    # one reuse cycle avoids nothing
    assert rollout(Rollout(reuse_cycles=1))[1]["targeted"]["textbooks_not_printed"] == 0


def test_scores_are_bounded_and_include_gender():
    s = load_units("state")
    from klasora.model.scores import STRESS, retention_risk, stress_score, sustainability_score
    assert "gender_gap" in STRESS
    assert stress_score(s).between(0, 1).all()
    assert retention_risk(s)[0].between(0, 1).all()
    sc, _ = sustainability_score(s)
    assert sc.between(0, 100).all()
    with pytest.raises(ValueError):
        sustainability_score(s, {"dropout": 0, "pressure": 0, "volume": 0, "flood": 0})


def test_retention_target_shifts_places_to_high_risk_states():
    rr = load_units("state").set_index("unit_name")["retention_risk"]
    base = run_scenario(ScenarioInput("jss", 300_000, 10_000, 20_000))
    tgt = run_scenario(ScenarioInput("jss", 300_000, 10_000, 20_000, overrides={"retention_weight": 1.5}))

    def avg(r):
        a = r.allocation
        return float((a["places"] * a["unit_name"].map(rr)).sum() / a["places"].sum())
    assert avg(tgt) > avg(base)


def test_global_lens_tags_nigeria_gaps():
    from klasora.global_lens import benchmark
    assert benchmark("Nigeria", "Lower-middle income", "lays")["quality"] == "carried_forward"
    assert benchmark("Nigeria", "Sub-Saharan Africa", "sec_ner")["quality"] == "missing"
    assert benchmark("Nigeria", "Sub-Saharan Africa", "oos_female_share")["value"] is None
    b = benchmark("Nigeria", "Sub-Saharan Africa", "pri_gpi")
    assert b["quality"] == "sparse" and b["year"] == 2010 and b["peers_with_data"] > 30


def test_new_tool_metrics_state_only():
    r = execute_tool("get_gap_summary", {"metric": "completion_drop", "top_n": 1}, ToolContext("state"))
    assert r["rows"][0]["unit_name"] == "Katsina"
    with pytest.raises(ToolError, match="state level"):
        execute_tool("get_gap_summary", {"metric": "reading"}, ToolContext("lga"))


def test_provided_data_helpers():
    from klasora.global_lens import AGGREGATES, enrolment_gap_children, gpi_series
    ng = gpi_series("Nigeria")
    assert ng["year"].max() == 2010 and 0.7 < ng["gpi"].iloc[-1] < 0.9
    assert not gpi_series(AGGREGATES["Sub-Saharan Africa"]).empty
    eg = enrolment_gap_children(35_000_000)
    assert eg["year"] == 2010 and eg["gap_pts"] > 0
    assert abs(eg["children"] - eg["gap_pts"] / 100 * 35_000_000) < 1
