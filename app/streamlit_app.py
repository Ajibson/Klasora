"""Klasora: Streamlit entry point and router (navigation, sidebar, theme)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st  # noqa: E402

_PKG = Path(__file__).resolve().parents[1] / "klasora"


@st.cache_resource
def _pkg_stamp() -> dict:
    return {}


_COMPONENTS = Path(__file__).resolve().parent / "components"


def _drop_stale_klasora() -> None:
    """After a redeploy, Streamlit Cloud re-runs changed app files but keeps the old `klasora` and `components`
    modules in memory, so new code can import names the cached modules lack (e.g. ImportError on a new helper).
    When any of those files changes, forget the cached modules so this run imports them fresh."""
    files = list(_PKG.rglob("*.py")) + list(_COMPONENTS.glob("*.py"))
    newest = max(p.stat().st_mtime_ns for p in files)
    stamp = _pkg_stamp()
    if stamp.get("mtime") != newest:
        stale = [n for n in sys.modules
                 if n in ("klasora", "components") or n.startswith(("klasora.", "components."))]
        for name in stale:
            del sys.modules[name]
        stamp["mtime"] = newest


_drop_stale_klasora()

from components import common  # noqa: E402,F401  (sets import paths)
from components import tutorial  # noqa: E402
from components.common import LEVEL_LABELS, current_country  # noqa: E402
from components.motion import app_motion  # noqa: E402
from components.ui import STATIC, chip, inject_css  # noqa: E402

from klasora.countries import COUNTRIES  # noqa: E402
from klasora.data import available_levels  # noqa: E402

st.set_page_config(page_title="Klasora", page_icon=str(STATIC / "klasora-icon.svg"), layout="wide",
                   initial_sidebar_state="auto")  # open on desktop, collapsed on phones
st.logo(str(STATIC / "klasora-mark.svg"), size="large", icon_image=str(STATIC / "klasora-icon.svg"))
inject_css()
app_motion()  # workspace motion: page entrance, KPI tweens, chart transitions (respects prefers-reduced-motion)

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

COUNTRY_PAGES = {"Home", "Command Centre", "Global Lens", "Scenario Planner", "Data and Method"}  # work for any country


def _on_country():
    st.session_state["country"] = st.session_state["_country_w"]  # persistent copy survives page changes
    c = COUNTRIES[st.session_state["country"]]
    st.session_state["level"] = c["primary_level"]
    st.session_state["gl_focus"] = c["benchmark_entity"]  # Global Lens follows the country


with st.sidebar:
    st.session_state.setdefault("country", "NG")
    st.session_state["_country_w"] = st.session_state["country"]  # widget mirrors the persistent value every run
    st.radio("Country", list(COUNTRIES), key="_country_w", on_change=_on_country, horizontal=True,
             format_func=lambda k: COUNTRIES[k]["short"],
             help="Nigeria: UBEC 2022 + MICS 2021 by state and LGA. Tanzania Mainland: BEST 2022 + DHS 2022 by "
                  "region. Command Centre and the Scenario Planner work for both.")
    country = current_country()
    st.html(f'<div class="k-brand-tag">{COUNTRIES[country]["authority"]} decision support</div>')
    levels = [lvl for lvl in COUNTRIES[country]["levels"] if lvl in available_levels()]
    if country == "NG" and "lga" in levels:
        st.radio("Geography", levels, format_func=lambda k: LEVEL_LABELS.get(k, k), key="level",
                 help="State figures are published (UBEC 2022). LGA figures are modelled by downscaling state totals.")
    from components.common import gaps as _gaps

    def _open_state():
        st.session_state["focus_state"] = st.session_state["nav_state"]
        st.session_state["goto_drilldown"] = True
        st.session_state["close_sidebar_on_phone"] = True

    if country == "NG":
        st.selectbox("Select state", ["—"] + sorted(_gaps("state")["unit_name"]), key="nav_state",
                     on_change=_open_state, help="Open a state's drill-down: LGA map, schools and recommended actions.")
    st.html(f'<div style="display:flex;flex-direction:column;gap:8px;margin-top:6px">'
            f'{chip("Data vintage: 2022", icon_name="calendar_month")}'
            f'{chip("Public primary schools", icon_name="school")}</div>')
    st.caption("*Where every classroom finds its light.*  \n10Alytics Global Hackathon 2026 · SDG 12 · "
               "Team Future Imagined")

if st.session_state.pop("goto_drilldown", False) and st.session_state.get("nav_state", "—") != "—":
    st.switch_page("views/state_drilldown.py")
tutorial.render(nav.title)
if current_country() != "NG" and nav.title not in COUNTRY_PAGES:
    st.info(f"**This page uses Nigeria's data.** It relies on indicators (MICS learning, completion, classroom "
            f"condition, flood risk) not yet loaded for {COUNTRIES[current_country()]['short']}. Command Centre and "
            "the Scenario Planner work for both countries.", icon=":material/flag:")
nav.run()
