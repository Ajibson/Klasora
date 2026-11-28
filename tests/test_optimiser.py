import numpy as np
import pytest

from klasora.config import PARAMS, with_overrides
from klasora.data import load_units
from klasora.model.gaps import compute_gaps
from klasora.optimiser.scenarios import ScenarioInput, baseline_comparison, run_scenario

TAU_T, TAU_C = PARAMS["target_ltr"].value, PARAMS["target_lcr"].value


def _run(**kw):
    base = dict(level="fixture", budget_ngn_million=5_000.0)
    base.update(kw)
    return run_scenario(ScenarioInput(**base))


def test_constraints_hold():
    res = _run(max_classrooms=200, max_new_teachers=400)
    a = res.allocation
    assert (a["places"] <= a["oos"] + 1e-6).all()
    assert (a["places"] <= TAU_C * (a["new_classrooms"] + a["classroom_surplus"]) + 1e-6).all()
    used = a["places"] / TAU_T + a["overcrowding_teachers_used"]
    assert (used <= a["new_teachers"] + a["net_redeployed"] + a["teacher_surplus"] + 1e-6).all()
    assert (a["overcrowding_teachers_used"] <= a["overcrowding_teacher_gap"] + 1e-6).all()
    m = res.metrics
    assert m["new_classrooms"] <= 200 and m["new_teachers"] <= 400
    assert m["cost_total"] <= 5_000 + 1e-6
    assert m["cost_total"] == pytest.approx(m["cost_capital"] + m["cost_recurring"] + m["cost_redeploy"])


def test_classrooms_without_teachers_reach_few():
    res = _run(max_classrooms=500, max_new_teachers=0)
    gaps = compute_gaps(load_units("fixture"), with_overrides({}))
    # Only existing surplus teachers can staff new places
    assert res.metrics["places_created"] <= TAU_T * gaps["teacher_surplus"].sum() + 1e-6
    staffed = _run(max_classrooms=500, max_new_teachers=2_000, overrides={"quality_weight": 0.0})
    assert staffed.metrics["places_created"] > res.metrics["places_created"]


def test_committed_classrooms_are_all_built_and_flagged():
    res = _run(max_classrooms=500, max_new_teachers=0, commit_classrooms=True)
    assert res.metrics["new_classrooms"] == 500
    assert any("Buildings without teachers" in n for n in res.notes)
    with pytest.raises(ValueError, match="Budget too small"):
        _run(max_classrooms=500, max_new_teachers=0, commit_classrooms=True, budget_ngn_million=10)


def test_redeploy_within_state_and_capped():
    res = _run(level="fixture", max_classrooms=300, max_new_teachers=50, redeploy=True)
    units = load_units("fixture").set_index("unit_id")
    gaps = compute_gaps(load_units("fixture"), with_overrides({})).set_index("unit_id")
    assert len(res.flows) > 0, "fixture has a within-state surplus, expected some redeployment"
    for _, f in res.flows.iterrows():
        assert units.loc[f.from_unit, "state_code"] == units.loc[f.to_unit, "state_code"]
    out = res.flows.groupby("from_unit")["teachers"].sum()
    for uid, moved in out.items():
        assert moved <= np.floor(0.3 * gaps.loc[uid, "teacher_surplus"]) + 1e-6
    assert res.allocation["net_redeployed"].sum() == pytest.approx(0)


def test_state_level_disables_redeploy():
    res = _run(redeploy=True, level="state", budget_ngn_million=100_000.0, max_classrooms=1_000,
               max_new_teachers=5_000)
    assert res.metrics["teachers_redeployed"] == 0
    assert any("disabled at state level" in n for n in res.notes)


def test_real_state_data_reconciles_with_ubec():
    """The model's national net teacher gap at 35:1 must equal UBEC's published 194,876."""
    gaps = compute_gaps(load_units("state"), with_overrides({}))
    net = gaps["learners"].sum() / TAU_T - gaps["teachers"].sum()
    assert round(net) == 194_876
    assert len(gaps) == 37


def test_beats_baselines_on_places_when_access_only():
    res = _run(max_classrooms=300, max_new_teachers=500, overrides={"quality_weight": 0.0})
    cmp = baseline_comparison(res).set_index("strategy")
    k = cmp.loc["Klasora (optimised)", "places_created"]
    assert k >= cmp.loc["Proportional to population", "places_created"]
    assert k >= cmp.loc["Greedy: biggest need first", "places_created"]


def test_scenario_id_deterministic():
    a = ScenarioInput(level="fixture", budget_ngn_million=10, overrides={"uptake": 0.6})
    b = ScenarioInput(level="fixture", budget_ngn_million=10, overrides={"uptake": 0.6})
    assert a.scenario_id() == b.scenario_id()
    assert a.scenario_id() != ScenarioInput(level="fixture", budget_ngn_million=11).scenario_id()
