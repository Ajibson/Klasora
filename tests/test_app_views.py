"""Headless tests for the redesigned app: every screen renders at both levels; key interactions work."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent / "app"
VIEWS = ["landing.py", "command_centre.py", "global_lens.py", "learning_quality.py", "retention_gender.py", "scenario_planner.py",
         "sustainability_targeting.py", "ask_klasora.py", "impact.py", "data_method.py", "state_drilldown.py"]


def _run(view: str, level: str = "state", **state) -> AppTest:
    at = AppTest.from_file(str(APP / "views" / view), default_timeout=120)
    at.session_state["level"] = level
    for k, v in state.items():
        at.session_state[k] = v
    return at.run()


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv("KLASORA_MODE", "offline")


def test_router_renders():
    at = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=120).run()
    assert not at.exception, [e.value for e in at.exception]


@pytest.mark.parametrize("level", ["state", "lga", "jss"])
@pytest.mark.parametrize("view", VIEWS)
def test_view_renders(view, level):
    at = _run(view, level)
    assert not at.exception, [e.value for e in at.exception]


@pytest.mark.parametrize("state_name", ["Kano", "Lagos", "FCT", "Imo", "Bayelsa"])
def test_drilldown_states(state_name):
    at = _run("state_drilldown.py", focus_state=state_name)
    assert not at.exception, [e.value for e in at.exception]
    assert at.selectbox[0].value == state_name


def test_planner_preset_and_save_to_compare():
    at = _run("scenario_planner.py")
    hope = next(b for b in at.button if b.label.startswith("Hope-Edu"))
    hope.click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.session_state["sp_classrooms"] == 13_000 and at.session_state["sp_teachers"] == 0
    assert at.session_state["sp_commit"] is True
    save = next(b for b in at.button if b.label == "Save to compare")
    save.click().run()
    assert len(at.session_state["saved_scenarios"]) == 1


def test_ask_replays_a_suggested_question():
    at = _run("ask_klasora.py")
    at.button(key="ask_q_q1").click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert len(at.session_state["chat"]["turns"]) == 1
    assert at.session_state["chat"]["turns"][0].unmatched_numbers == []


def test_tutorial_skipped_on_landing():
    at = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=120).run()
    assert not at.exception, [e.value for e in at.exception]
    assert "tour_seen" not in at.session_state
    assert not any(b.key == "tour_replay" for b in at.button)


def test_tutorial_opens_on_first_app_page_and_steps():
    at = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=120).run()
    at.switch_page("views/command_centre.py").run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.session_state["tour_seen"] is True
    at.button(key="tour_next").click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.session_state["tour_step"] == 1


def test_every_page_has_a_guide():
    import sys
    sys.path.insert(0, str(APP))
    from components.tutorial import PAGE_GUIDES, TOUR
    titles = {"Command Centre", "Global Lens", "Retention and Gender", "Scenario Planner",
              "Sustainability Targeting", "Ask Klasora", "Impact", "Data and Method", "State drill-down"}
    assert titles <= set(PAGE_GUIDES)
    for step in TOUR:
        assert step["page"] is None or (APP / step["page"]).exists()


@pytest.mark.parametrize("state_name,flagged", [("Zamfara", False), ("Oyo", True)])
def test_drilldown_data_note_only_when_flagged(state_name, flagged):
    at = _run("state_drilldown.py", focus_state=state_name)
    assert not at.exception, [e.value for e in at.exception]
    notes = [w.value for w in at.warning if w.value.startswith("Data note")]
    assert bool(notes) == flagged and not any("nan" in n for n in notes)


@pytest.mark.parametrize("view", VIEWS)
def test_view_renders_with_tanzania_selected(view):
    """Command Centre and the Scenario Planner switch to Tanzania; every other page must still render (Nigeria data)."""
    at = _run(view, "tz_region", country="TZ")
    assert not at.exception, [e.value for e in at.exception]


def test_command_centre_shows_tanzania():
    at = _run("command_centre.py", "tz_region", country="TZ")
    text = " ".join(m.value for m in at.markdown) + " ".join(h.value for h in at.subheader)
    assert "Tanzania" in text and "Nigeria" not in " ".join(h.value for h in at.subheader)
