"""Klasora: Streamlit entry point and router (navigation, sidebar, theme)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401  (sets import paths)
from components.common import LEVEL_LABELS  # noqa: E402
from components.ui import STATIC, chip, inject_css  # noqa: E402

from klasora.data import available_levels  # noqa: E402

st.set_page_config(page_title="Klasora", page_icon=str(STATIC / "klasora-icon.svg"), layout="wide",
                   initial_sidebar_state="expanded")
st.logo(str(STATIC / "klasora-mark.svg"), size="large", icon_image=str(STATIC / "klasora-icon.svg"))
inject_css()

VIEWS = Path(__file__).resolve().parent / "views"
pages = {
    "Plan": [
        st.Page(VIEWS / "command_centre.py", title="Command Centre", icon=":material/dashboard:", default=True),
        st.Page(VIEWS / "scenario_planner.py", title="Scenario Planner", icon=":material/tune:"),
        st.Page(VIEWS / "state_drilldown.py", title="State drill-down", icon=":material/travel_explore:"),
        st.Page(VIEWS / "retention.py", title="Transition & Retention", icon=":material/stairs:"),
        st.Page(VIEWS / "sustainability.py", title="Sustainability Learning", icon=":material/eco:"),
        st.Page(VIEWS / "ask_klasora.py", title="Ask Klasora", icon=":material/auto_awesome:"),
    ],
    "Evidence": [
        st.Page(VIEWS / "impact_method.py", title="Impact & Method", icon=":material/verified_user:"),
    ],
}
nav = st.navigation(pages)

with st.sidebar:
    st.html('<div class="k-brand-tag">UBEC · SUBEB decision support</div>')
    levels = available_levels()
    if "lga" in levels:
        st.radio("Geography", levels, format_func=lambda k: LEVEL_LABELS.get(k, k), key="level",
                 help="State figures are published (UBEC 2022). LGA figures are modelled by downscaling state totals.")
    st.html(f'<div style="display:flex;flex-direction:column;gap:8px;margin-top:6px">'
            f'{chip("Data vintage: 2022", icon_name="calendar_month")}'
            f'{chip("Public primary schools", icon_name="school")}</div>')
    st.caption("*Where every classroom finds its light.*  \n10Alytics Global Hackathon 2026 · SDG 12 · "
               "Team Future Imagined")

nav.run()
