"""Klasora: Streamlit entry point and router (navigation, sidebar, theme)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st  # noqa: E402

_PKG = Path(__file__).resolve().parents[1] / "klasora"


@st.cache_resource
def _pkg_stamp() -> dict:
    return {}


def _drop_stale_klasora() -> None:
    """After a redeploy, Streamlit Cloud re-runs changed app files but keeps the old `klasora` modules in memory,
    so new views can import names the cached modules lack. When any package file changes, forget the cached
    modules so this run imports them fresh."""
    newest = max(p.stat().st_mtime_ns for p in _PKG.rglob("*.py"))
    stamp = _pkg_stamp()
    if stamp.get("mtime") != newest:
        for name in [n for n in sys.modules if n == "klasora" or n.startswith("klasora.")]:
            del sys.modules[name]
        stamp["mtime"] = newest


_drop_stale_klasora()

from components import common  # noqa: E402,F401  (sets import paths)
from components import tutorial  # noqa: E402
from components.common import LEVEL_LABELS  # noqa: E402
from components.ui import STATIC, chip, inject_css  # noqa: E402

from klasora.data import available_levels  # noqa: E402

st.set_page_config(page_title="Klasora", page_icon=str(STATIC / "klasora-icon.svg"), layout="wide",
                   initial_sidebar_state="auto")  # open on desktop, collapsed on phones
st.logo(str(STATIC / "klasora-mark.svg"), size="large", icon_image=str(STATIC / "klasora-icon.svg"))
inject_css()

VIEWS = Path(__file__).resolve().parent / "views"
pages = {
    "Overview": [
        st.Page(VIEWS / "landing.py", title="Home", icon=":material/home:", default=True),
        st.Page(VIEWS / "command_centre.py", title="Command Centre", icon=":material/dashboard:"),
        st.Page(VIEWS / "global_lens.py", title="Global Lens", icon=":material/public:"),
        st.Page(VIEWS / "learning_quality.py", title="Learning Quality", icon=":material/menu_book:"),
    ],
    "Plan": [
        st.Page(VIEWS / "retention_gender.py", title="Retention and Gender", icon=":material/balance:"),
        st.Page(VIEWS / "scenario_planner.py", title="Scenario Planner", icon=":material/tune:"),
        st.Page(VIEWS / "sustainability_targeting.py", title="Sustainability Targeting", icon=":material/eco:"),
        st.Page(VIEWS / "ask_klasora.py", title="Ask Klasora", icon=":material/auto_awesome:"),
    ],
    "Evidence": [
        st.Page(VIEWS / "impact.py", title="Impact", icon=":material/monitoring:"),
        st.Page(VIEWS / "data_method.py", title="Data and Method", icon=":material/verified_user:"),
    ],
    "": [st.Page(VIEWS / "state_drilldown.py", title="State drill-down", icon=":material/travel_explore:",
                 visibility="hidden")],
}
nav = st.navigation(pages)

with st.sidebar:
    st.html('<div class="k-brand-tag">UBEC · SUBEB decision support</div>')
    levels = available_levels()
    if "lga" in levels:
        st.radio("Geography", levels, format_func=lambda k: LEVEL_LABELS.get(k, k), key="level",
                 help="State figures are published (UBEC 2022). LGA figures are modelled by downscaling state totals.")
    from components.common import gaps as _gaps

    def _open_state():
        st.session_state["focus_state"] = st.session_state["nav_state"]
        st.session_state["goto_drilldown"] = True
        st.session_state["close_sidebar_on_phone"] = True

    st.selectbox("Select state", ["—"] + sorted(_gaps("state")["unit_name"]), key="nav_state", on_change=_open_state,
                 help="Open a state's drill-down: LGA map, schools and recommended actions.")
    st.html(f'<div style="display:flex;flex-direction:column;gap:8px;margin-top:6px">'
            f'{chip("Data vintage: 2022", icon_name="calendar_month")}'
            f'{chip("Public primary schools", icon_name="school")}</div>')
    st.caption("*Where every classroom finds its light.*  \n10Alytics Global Hackathon 2026 · SDG 12 · "
               "Team Future Imagined")

if st.session_state.pop("goto_drilldown", False) and st.session_state.get("nav_state", "—") != "—":
    st.switch_page("views/state_drilldown.py")
tutorial.render(nav.title)
nav.run()
