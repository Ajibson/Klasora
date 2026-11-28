"""Headless smoke tests: every page renders without exceptions (on whatever data level is available)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent / "app"
PAGES = ["streamlit_app.py", "pages/1_Map_and_Gaps.py", "pages/2_Scenario_Builder.py", "pages/3_Compare.py", "pages/4_Ask_Klasora.py",
         "pages/6_Methodology_and_Data.py"]


@pytest.mark.parametrize("page", PAGES)
def test_page_renders(page, monkeypatch):
    monkeypatch.setenv("KLASORA_MODE", "offline")
    at = AppTest.from_file(str(APP / page), default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]


def test_scenario_builder_shows_impact():
    at = AppTest.from_file(str(APP / "pages/2_Scenario_Builder.py"), default_timeout=60).run()
    labels = [m.label for m in at.metric]
    assert "School places for out-of-school children" in labels
    assert "Resource waste avoided" in labels
