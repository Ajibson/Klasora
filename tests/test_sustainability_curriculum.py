"""Sustainability curriculum (SDG 12.8): class kits + teacher training in the same targeted states."""

import pytest

from klasora.agent.tools import ToolContext, execute_tool
from klasora.sustainability import Curriculum, Rollout, curriculum_rollout, rollout


def test_curriculum_arithmetic():
    t, m = curriculum_rollout(Curriculum(budget_ngn=0.5e9, kit_cost_ngn=200_000, training_cost_ngn=50_000,
                                         learners_per_kit=40, years_in_use=4))
    tg = m["targeted"]
    assert tg["classes_equipped"] <= 0.5e9 // 250_000 and tg["classes_equipped"] > 0.99 * (0.5e9 // 250_000)
    assert tg["teachers_trained"] == tg["classes_equipped"]
    assert tg["learner_years"] == pytest.approx(tg["classes_equipped"] * 40 * 4)
    assert tg["cost_ngn"] <= 0.5e9
    assert tg["readers_not_reprinted"] == pytest.approx(tg["learners_per_year"] * 3)


def test_curriculum_goes_to_the_same_top_states_as_textbooks():
    r = Rollout(top_n=10)
    t, _ = rollout(r)
    ct, _ = curriculum_rollout(Curriculum(), r)
    assert set(t.loc[t["learners_targeted"] > 0, "unit_name"]) == set(ct.loc[ct["classes_targeted"] > 0, "unit_name"])


def test_zero_budget_and_targeting_gain():
    _, m0 = curriculum_rollout(Curriculum(budget_ngn=0))
    assert m0["targeted"]["classes_equipped"] == 0
    _, m = curriculum_rollout(Curriculum())
    assert m["targeting_gain"] > 0


def test_tool_reports_curriculum_only_when_asked():
    ctx = ToolContext(level="state")
    assert "curriculum" not in execute_tool("plan_sustainability_rollout", {}, ctx)
    out = execute_tool("plan_sustainability_rollout", {"curriculum_budget_ngn": 5e8}, ctx)
    assert out["curriculum"]["targeted_top_n"]["teachers_trained"] > 0
