"""Landing page (design: design/stitch/klasora_landing_desktop + _mobile). Every figure is computed from the same
code as the app; nothing on this page is typed in by hand."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.common import gaps  # noqa: E402
from components.maps import choropleth  # noqa: E402
from components.motion import landing_motion  # noqa: E402
from components.ui import icon  # noqa: E402

from klasora.config import PROCESSED_DIR  # noqa: E402
from klasora.countries import COUNTRIES  # noqa: E402
from klasora.data import DATASETS  # noqa: E402
from klasora.global_lens import benchmark, global_trends_summary  # noqa: E402
from klasora.learning import national  # noqa: E402
from klasora.model.gaps import national_summary  # noqa: E402
from klasora.optimiser.scenarios import ScenarioInput, baseline_comparison, run_scenario  # noqa: E402
from klasora.sustainability import curriculum_rollout, rollout  # noqa: E402

REPO = "https://github.com/Ajibson/Klasora"


@st.cache_data(show_spinner=False)
def figures(data_version: int) -> dict:  # keyed on the data file's version
    s = gaps("state")
    nat = national_summary(s)
    clean = s[s["data_quality_flag"].fillna("") == ""]
    worst = clean.loc[clean["ltr"].idxmax()]
    A = run_scenario(ScenarioInput("state", 107_900, 13_000, 0, commit_classrooms=True))
    cmp = baseline_comparison(A).set_index("strategy")["places_created"]
    floor = cmp["No new resources (existing spare capacity only)"]
    B = run_scenario(ScenarioInput("state", 500_000, 13_000, 194_876, commit_classrooms=True))
    C = run_scenario(ScenarioInput("lga", 120_000, 13_000, 0, commit_classrooms=True, redeploy=True))
    _, sm = rollout()
    _, cm = curriculum_rollout()
    R = run_scenario(ScenarioInput("state", 600_000, 13_000, 194_876, commit_classrooms=True,
                                   repair_budget_ngn_million=100_000))
    T = global_trends_summary()
    tz = gaps("tz_region")
    lays = benchmark("Nigeria", "Lower-middle income", "lays")
    g = s.loc[s["pry_gpi"].idxmin()]
    w = pd.read_csv(PROCESSED_DIR / "global_wdi.csv")
    ssa = w[(w["indicator_code"] == "SE.SEC.CMPT.LO.ZS") & (w["country_code"] == "SSF")].sort_values("year").iloc[-1]
    return {
        "oos": nat["oos"], "ltr": nat["ltr"], "worst_state": worst["unit_name"], "worst_ltr": worst["ltr"],
        "shortage": s["learners"].sum() / 35 - s["teachers"].sum(),
        "ssa_lsec": ssa["value"], "ssa_year": int(ssa["year"]),
        "a_gain": A.metrics["places_created"] - floor, "a_greedy_gain": cmp["Greedy: biggest need first"] - floor,
        "a_cpp": A.metrics["cost_total"] / (A.metrics["places_created"] - floor),
        "b_ltr0": B.metrics["ltr_before"], "b_ltr1": B.metrics["ltr_after"],
        "redeployed": C.metrics["teachers_redeployed"],
        "books": sm["targeted"]["textbooks_not_printed"], "gain": sm["targeting_gain"],
        "lays": lays["value"], "lays_peer": lays["peer_median"],
        "gpi_state": g["unit_name"], "gpi": g["pry_gpi"],
        "classes": cm["targeted"]["classes_equipped"], "repaired": R.metrics["classrooms_repaired"],
        "made_safe": R.metrics["learners_made_safe"], "reading": national("reading")["total"],
        "oos_2015": T["oos_change_since_2015"], "ssa_share": T["ssa_share_last"],
        "tz_regions": len(tz), "tz_ltr": tz["learners"].sum() / tz["teachers"].sum(),
        "tz_short": tz["learners"].sum() / 45 - tz["teachers"].sum(),
    }


F = figures(DATASETS["state"].stat().st_mtime_ns)
# "biggest need first" can add no places at all (it builds where no teacher can staff the rooms): say so in words
GREEDY = "none" if round(F["a_greedy_gain"]) <= 0 else f"+{F['a_greedy_gain']:,.0f}"
stress = gaps("state")


def open_app():
    st.session_state["goto_app"] = True


if st.session_state.pop("goto_app", False):
    st.switch_page("views/command_centre.py")

landing_motion()  # entrance, scroll-reveal, count-up and hover motion (respects prefers-reduced-motion)

# ---- page chrome: full-width landing, no app sidebar ----------------------------------------------------------
st.html("""<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stSidebarCollapseButton"],
[data-testid="stExpandSidebarButton"] { display: none !important; }
.block-container { max-width: 1240px; padding-top: 3.8rem; }
.l-nav { display:flex; align-items:center; justify-content:space-between; gap:16px; padding: 10px 0 18px 0;
         border-bottom: 1px solid var(--k-line); margin-bottom: 8px; flex-wrap: wrap; }
.l-brand { display:flex; align-items:center; gap:10px; font-family:'Plus Jakarta Sans',sans-serif; font-weight:700;
           font-size: 22px; color: var(--k-gold); text-decoration:none; }
.l-brand small { display:block; font-family:Inter,sans-serif; font-weight:400; font-size:12.5px; color: var(--k-faint); }
.l-links { display:flex; gap: 22px; flex-wrap: wrap; }
.l-links a { color: var(--k-muted); text-decoration:none; font-size: 15px; }
.l-links a:hover { color: var(--k-ink); }
.l-hero { display:grid; grid-template-columns: minmax(0,1.15fr) minmax(0,1fr); gap: 40px; align-items:center; padding: 36px 0 8px 0; }
.l-hero h1 { font-family:'Plus Jakarta Sans',sans-serif; font-size: clamp(34px, 4.4vw, 54px); line-height: 1.06;
             letter-spacing: -0.02em; margin: 0 0 18px 0; color: var(--k-ink); }
.l-hero p.lede { font-size: 18px; color: var(--k-muted); max-width: 620px; margin: 0 0 6px 0; }
.l-fine { font-size: 13px; color: var(--k-faint); margin-top: 14px; }
.l-chips { display:grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 10px; margin-top: 12px; }
.l-chip { background: var(--k-s1); border: 1px solid var(--k-line); border-radius: 12px; padding: 10px 12px; }
.l-chip .k { font-size: 12px; color: var(--k-faint); }
.l-chip .v { font-family:'JetBrains Mono',monospace; font-size: 22px; font-weight: 600; color: var(--k-ink); }
.l-section { padding: 44px 0 8px 0; scroll-margin-top: 70px; }
.l-section h2 { font-family:'Plus Jakarta Sans',sans-serif; font-size: clamp(26px, 3vw, 36px); line-height:1.12;
                letter-spacing:-0.015em; margin: 0 0 18px 0; color: var(--k-ink); }
.l-grid { display:grid; gap: 16px; }
.l-g4 { grid-template-columns: repeat(4, minmax(0,1fr)); }
.l-g3 { grid-template-columns: repeat(3, minmax(0,1fr)); }
.l-stat .v { font-family:'JetBrains Mono',monospace; font-size: clamp(30px, 3.2vw, 42px); font-weight: 600; color: var(--k-ink); line-height:1.1; }
.l-stat .d { color: var(--k-muted); font-size: 15px; margin: 6px 0 10px 0; }
.l-card h3 { font-family:'Plus Jakarta Sans',sans-serif; font-size: 20px; margin: 8px 0 6px 0; color: var(--k-ink); }
.l-card p { color: var(--k-muted); font-size: 15px; margin: 0 0 12px 0; }
.l-metric { border-top: 1px solid var(--k-line); padding-top: 10px; display:flex; justify-content:space-between; gap: 8px;
            font-size: 13.5px; color: var(--k-faint); }
.l-metric b { font-family:'JetBrains Mono',monospace; color: var(--k-gold); font-weight:600; }
.l-trace { font-family:'JetBrains Mono',monospace; font-size: 13px; background: var(--k-s2); border-radius: 8px;
           padding: 8px 10px; color: var(--k-muted); }
.l-band { background: linear-gradient(120deg, rgba(67,56,202,.22), rgba(245,181,68,.14)); border: 1px solid var(--k-line);
          border-radius: 20px; padding: 32px; }
.l-src { font-size: 12.5px; color: var(--k-faint); }
.l-sdg { background: rgba(11,18,32,.25); border: 1px solid var(--k-line); border-radius: 14px; padding: 14px 16px; }
.l-sdg b { display:block; font-family:'JetBrains Mono',monospace; font-size: 26px; color: var(--k-gold); }
.l-sdg span { display:block; font-weight:600; color: var(--k-ink); margin: 2px 0 4px 0; }
.l-sdg em { font-style: normal; font-size: 14px; color: var(--k-muted); }
.l-foot { border-top: 1px solid var(--k-line); margin-top: 40px; padding: 22px 0 30px 0; display:flex; justify-content:space-between;
          gap: 16px; flex-wrap: wrap; color: var(--k-faint); font-size: 14px; }
.l-foot a { color: var(--k-muted); text-decoration:none; margin-left: 18px; }
/* hero: full-bleed classroom photo under a pre-dawn gradient, centred text (Stitch landing v3) */
section.stMain, [data-testid="stMain"] { overflow-x: hidden; }
.st-key-l_hero { width: 100vw !important; max-width: none !important; margin-left: calc(50% - 50vw); margin-right: calc(50% - 50vw);
  position: relative; align-items: center; text-align: center; gap: 22px;
  padding: clamp(64px, 9vw, 112px) max(20px, calc(50vw - 470px)) clamp(48px, 6vw, 80px);
  /* photo and gradient are layered in components/motion.py so the photo can animate on its own */
  border-bottom: 1px solid var(--k-line); }
.st-key-l_hero > div { width: 100%; }
.l-hero2 h1 { font-family:'Plus Jakarta Sans',sans-serif; font-size: clamp(34px, 5vw, 60px); line-height: 1.06;
  letter-spacing: -0.02em; margin: 0 auto 18px auto; color: #FAF7F2; max-width: 900px; text-wrap: balance;
  text-shadow: 0 2px 18px rgba(0,0,0,.35); }
.l-hero2 p { font-size: clamp(16px, 1.6vw, 19px); color: #D9E2FD; max-width: 680px; margin: 0 auto; text-wrap: pretty; }
.l-hero2 .fine { font-size: 13px; color: #C7C4D7; margin-top: 4px; }
.st-key-l_hero_btns { justify-content: center; }
/* map section */
.l-maphead { display:flex; align-items:flex-end; justify-content:space-between; gap: 16px; flex-wrap: wrap; }
.l-maphead p { color: var(--k-muted); font-size: 16px; margin: -8px 0 0 0; }
.st-key-l_mapcard { border: 1px solid rgba(245,181,68,.4) !important; border-radius: 20px; padding: 20px;
  background: var(--k-s1); box-shadow: 0 0 24px rgba(245,181,68,.12); }
.l-fig { background: var(--k-s2); border: 1px solid var(--k-line); border-radius: 14px; padding: 16px 18px; margin-bottom: 14px; }
.l-fig.hot { border-color: rgba(245,181,68,.5); }
.l-fig .k { font-size: 13px; color: var(--k-muted); }
.l-fig .v { font-family:'JetBrains Mono',monospace; font-size: clamp(26px, 2.6vw, 34px); font-weight: 600; line-height: 1.2; }
.l-fig .s { font-size: 12.5px; color: var(--k-faint); margin-top: 2px; }
@media (max-width: 900px) {
  .l-hero { grid-template-columns: minmax(0,1fr); gap: 20px; padding-top: 18px; }
  .l-g4 { grid-template-columns: repeat(2, minmax(0,1fr)); }
  .l-g3 { grid-template-columns: minmax(0,1fr); }
  .l-links { display:none; }
}
@media (max-width: 520px) { .l-g4, .l-chips { grid-template-columns: minmax(0,1fr); } .l-band { padding: 22px; } }
</style>""")

# ---- header -----------------------------------------------------------------------------------------------------
st.html(f"""<div class="l-nav" id="top">
<a class="l-brand" href="#top">{icon('wb_twilight')}<span>Klasora<small>Where every classroom finds its light.</small></span></a>
<nav class="l-links" aria-label="Landing navigation"><a href="#start">Start</a><a href="#nigeria-map">Map</a><a href="#planners">For planners</a><a href="#how-it-works">How it works</a><a href="#features">Features</a>
<a href="#evidence">Evidence</a><a href="#methodology">Method</a></nav></div>""")

# ---- hero: full-bleed photo, centred message and actions ----------------------------------------------------------
with st.container(key="l_hero"):
    HEADLINE = "Put Education Resources Where Children Need Them Most."
    words = " ".join(f'<span class="l-w" style="--i:{i}">{w}</span>' for i, w in enumerate(HEADLINE.split()))
    st.html(f"""<div class="l-hero2"><h1 aria-label="{HEADLINE}">{words}</h1>
<p>Klasora shows education planners where children are missing from school, where teachers and classrooms are
stretched or sitting idle, and where to act first, with every number traced to its source.</p></div>""")
    with st.container(horizontal=True, gap="small", key="l_hero_btns"):
        st.button("Explore Klasora", type="primary", on_click=open_app, key="l_open_top",
                  icon=":material/arrow_forward:", icon_position="right")
        st.link_button("See it on GitHub", REPO, icon=":material/code:")
    st.html('<div class="l-hero2"><p class="fine">Built for the 10Alytics Global Hackathon 2026, SDG 12 Education '
            'track. Data sources documented. Modelled and assumed figures clearly labelled. Illustrative photo.</p></div>')

# ---- 3-step tour: the shortest path through the app's main idea ----------------------------------------------------
GO = {"cc": "views/command_centre.py", "sp": "views/scenario_planner.py", "ask": "views/ask_klasora.py"}


def go(target: str, preset: str | None = None):
    if preset:
        st.session_state["planner_preset"] = preset
    st.session_state["goto_page"] = target


if (tgt := st.session_state.pop("goto_page", None)) in GO:
    st.switch_page(GO[tgt])

st.html(f"""<div class="l-section" id="start" style="padding-bottom:0"><h2>Try it in three steps</h2>
<div class="l-grid l-g3">
<div class="k-card l-card"><div class="k-eyebrow">Step 1 · Command Centre</div><h3>See where it hurts</h3>
<p>The stress map and the five most underserved states.</p></div>
<div class="k-card l-card"><div class="k-eyebrow">Step 2 · Scenario Planner</div><h3>Place 13,000 classrooms</h3>
<p>The Hope-Edu preset, already loaded. Compare Klasora with "biggest need first".</p>
<div class="l-metric"><span>Extra places from 13,000 classrooms (vs "biggest need first")</span><b>+{F['a_gain']:,.0f} vs {GREEDY}</b></div></div>
<div class="k-card l-card"><div class="k-eyebrow">Step 3 · Ask Klasora</div><h3>Ask why</h3>
<p>Pick a question. The assistant runs the tools and shows its working.</p></div>
</div></div>""")
t1, t2, t3 = st.container(key="l_rv_steps").columns(3)
t1.button("1 · Open Command Centre", icon=":material/dashboard:", width="stretch", on_click=go, args=("cc",),
          key="l_step1")
t2.button("2 · Run the Hope-Edu scenario", icon=":material/tune:", type="primary", width="stretch", on_click=go,
          args=("sp", "hope_edu_classrooms_only"), key="l_step2")
t3.button("3 · Ask Klasora", icon=":material/auto_awesome:", width="stretch", on_click=go, args=("ask",),
          key="l_step3")

# ---- Pressure map (its own section, below the hero): Nigeria or Tanzania ---------------------------------------------
def open_country(code: str):
    st.session_state["country"] = code
    st.session_state["level"] = COUNTRIES[code]["primary_level"]
    st.session_state["goto_app"] = True


MC = st.session_state.get("l_map_country") or "NG"
if MC == "NG":
    mdata, mlevel = stress, "state"
    mhead, msub = "Where pressure is highest across Nigeria", ("Northern states carry the most crowded classrooms and "
                                                                "the most children out of school.")
    msrc = "Education pressure by state: crowded classes, children out of school and gender gaps combined (UBEC 2022, MICS 2021)"
else:
    mdata, mlevel = gaps("tz_region"), "tz_region"
    zshare = (mdata.groupby("zone")["oos"].sum() / mdata["oos"].sum()).sort_values(ascending=False)
    zn = COUNTRIES["TZ"]["zones"]
    mhead = "Where pressure is highest across Tanzania"
    msub = (f"The {zn[zshare.index[0]]} and {zn[zshare.index[1]]} zones hold {zshare.iloc[:2].sum():.0%} of "
            "primary-age children out of school.")
    msrc = ("Education pressure by region: crowded classes, children out of school and gender gaps combined "
            "(BEST 2022, DHS 2022)")
mh, mb = st.container(key="l_rv_maphead").columns([3, 1], vertical_alignment="bottom")
mh.html(f"""<div class="l-section" id="nigeria-map" style="padding-bottom:0"><div class="l-maphead"><div>
<h2>{mhead}</h2>
<p>{msub}</p></div></div></div>""")
with mb:
    st.segmented_control("Country", list(COUNTRIES), format_func=lambda k: COUNTRIES[k]["short"], default="NG",
                         key="l_map_country", label_visibility="collapsed", width="stretch")
    st.button("Explore interactive map", icon=":material/arrow_forward:", icon_position="right", on_click=open_country,
              args=(MC,), width="stretch", key="l_map_open")
with st.container(key="l_mapcard"):
    mcol, fcol = st.columns([2, 1], gap="large", vertical_alignment="center")
    with mcol:
        st100 = mdata["stress_score"] * 100
        band = pd.cut(st100, [-1, 25, 50, 75, 101], labels=["Low", "Moderate", "High", "Critical"]).astype(str)
        st.plotly_chart(choropleth(mdata.assign(st100=st100, band=band + " pressure",
                                                ltr_s=mdata["ltr"].round(1).astype(str) + " : 1",
                                                gpi_s=mdata["pry_gpi"].round(2).astype(str)),
                                   "st100", mlevel, "Stress score (0–100)", fmt=".0f", height=440, zmin=0, zmax=100,
                                   bands=[(12.5, "Low pressure"), (37.5, "Moderate pressure"),
                                          (62.5, "High pressure"), (87.5, "Critical pressure")],
                                   hover_cols={"band": "Pressure", "ltr_s": "Learners per teacher",
                                               "gpi_s": "Girls per boy"}),
                        width="stretch", config={"displayModeBar": False}, key=f"l_map_{MC}")
        st.html(f'<p class="l-src" style="text-align:center;margin-top:-8px">{msrc}</p>')
    with fcol:
        if MC == "NG":
            st.html(f"""<div class="l-fig hot"><div class="k">Most crowded classrooms</div>
<div class="v l-count l-num" style="color:var(--k-gold)">{F['worst_state']} {F['worst_ltr']:.0f}:1</div>
<div class="s">learners per teacher vs {F['ltr']:.1f}:1 nationally · UBEC 2022</div></div>
<div class="l-fig"><div class="k">Out-of-school children</div>
<div class="v l-count l-num" style="color:var(--k-coral)">{F['oos'] / 1e6:.2f}M</div>
<div class="s">primary age · MICS 2021 × UBEC 2022</div></div>
<div class="l-fig"><div class="k">Retention: primary to secondary</div>
<div class="v l-count l-num" style="color:var(--k-teal)">73% → 68%</div>
<div class="s">completion, primary → junior secondary · proxy · MICS 2021</div></div>""")
        else:
            w_ = mdata.loc[mdata["ltr"].idxmax()]
            L_, T_, C_ = mdata["learners"].sum(), mdata["teachers"].sum(), mdata["classrooms"].sum()
            st.html(f"""<div class="l-fig hot"><div class="k">Most crowded classrooms</div>
<div class="v l-count l-num" style="color:var(--k-gold)">{w_['unit_name']} {w_['ltr']:.0f}:1</div>
<div class="s">learners per teacher vs {L_ / T_:.1f}:1 nationally (standard 45) · BEST 2022</div></div>
<div class="l-fig"><div class="k">Out-of-school children</div>
<div class="v l-count l-num" style="color:var(--k-coral)">{mdata['oos'].sum() / 1e6:.2f}M</div>
<div class="s">primary age (7–13) · DHS 2022 attendance × BEST 2022</div></div>
<div class="l-fig"><div class="k">Learners per classroom</div>
<div class="v l-count l-num" style="color:var(--k-teal)">{L_ / C_:.0f}:1</div>
<div class="s">government primary schools vs the 45:1 standard · BEST 2022</div></div>""")

# ---- problem ----------------------------------------------------------------------------------------------------
st.html(f"""<div class="l-section" id="evidence"><h2>Resources are not reaching the children who need them.</h2>
<div class="l-grid l-g4">
<div class="k-card l-stat"><div class="v l-count l-num">{F['oos'] / 1e6:.2f}M</div><div class="d">primary-age children out of school in Nigeria</div><div class="l-src">MICS 2021 × UBEC 2022</div></div>
<div class="k-card l-stat"><div class="v l-count l-num">{F['worst_ltr']:.0f}:1</div><div class="d">learners per teacher in {F['worst_state']}, vs {F['ltr']:.1f}:1 nationally</div><div class="l-src">UBEC 2022 · public primary</div></div>
<div class="k-card l-stat"><div class="v l-count l-num">{F['shortage']:,.0f}</div><div class="d">public primary teacher shortage at the 1:35 norm</div><div class="l-src">UBEC 2022/23 audit (reproduced exactly)</div></div>
<div class="k-card l-stat"><div class="v l-count l-num">{F['ssa_lsec']:.0f}%</div><div class="d">complete lower secondary in Sub-Saharan Africa</div><div class="l-src">World Bank WDI, {F['ssa_year']}</div></div>
</div><p style="color:var(--k-muted);font-size:17px;margin-top:18px">When teachers, classrooms and books are in the
wrong places, children drop out and resources go to waste.</p></div>""")

# ---- who it is for: how the planner's work changes ----------------------------------------------------------------
st.html(f"""<div class="l-section" id="planners"><h2>An AI analyst for every education planner.</h2>
<p style="color:var(--k-muted);font-size:17px;margin:-6px 0 18px 0;max-width:820px">Built for planning officers at UBEC,
the 37 State Universal Basic Education Boards and the Federal Ministry of Education. The AI does the analyst's
legwork. The planner keeps the decision.</p>
<div class="l-grid l-g4">
<div class="k-card l-card">{icon('table_view')}<h3>Find the gaps</h3><p><b>Before:</b> copy tables out of
PDF digests and reconcile them by hand.<br><b>Now:</b> one map, with a source and year on every figure.</p></div>
<div class="k-card l-card">{icon('tune')}<h3>Allocate</h3><p><b>Before:</b> proportional shares or "biggest need
first".<br><b>Now:</b> an optimiser that puts each classroom where a teacher can staff it.</p></div>
<div class="k-card l-card">{icon('bolt')}<h3>Answer "what if?"</h3><p><b>Before:</b> send it to an analyst and wait.
<br><b>Now:</b> move a slider or ask in plain English, and the scenario solves in under a second.</p></div>
<div class="k-card l-card">{icon('verified_user')}<h3>Defend it</h3><p><b>Before:</b> figures with no trail.<br>
<b>Now:</b> a tool trace, an assumptions register and data-quality tags.</p></div>
</div></div>""")

# ---- how it works -----------------------------------------------------------------------------------------------
st.html(f"""<div class="l-section" id="how-it-works"><h2>How it works</h2><div class="l-grid l-g3">
<div class="k-card l-card">{icon('map')}<h3>See the gaps</h3><p>Map out-of-school children, teacher and classroom
pressure, and the gender gap, state by state and LGA by LGA.</p>
<div class="l-metric"><span>{F['gpi_state']}: girls per boy in primary</span><b>{F['gpi']:.2f}</b></div></div>
<div class="k-card l-card">{icon('tune')}<h3>Plan the response</h3><p>Set a budget and priorities. An optimiser decides where
teachers and classrooms go, compared with naive plans.</p>
<div class="l-metric"><span>Extra places from 13,000 classrooms (vs "biggest need first")</span><b>+{F['a_gain']:,.0f} vs {GREEDY}</b></div></div>
<div class="k-card l-card">{icon('auto_awesome')}<h3>Ask in plain English</h3><p>An AI assistant answers by running the
optimiser and data tools, and shows its working.</p>
<div class="l-trace">run_scenario(classrooms=13000)<br>→ tool trace attached · numbers checked</div></div>
</div></div>""")

# ---- features ---------------------------------------------------------------------------------------------------
FEAT = [
    ("public", "Global Lens", "Global trends in access, learning, out-of-school children and gender parity, a world "
     "map of the track's four datasets, and where any country stands among its peers.",
     "World out-of-school children since 2015", f"{F['oos_2015']:+.1%}"),
    ("menu_book", "Learning Quality", "Which children can read and do basic maths, by state, sex, location and wealth, "
     "and how learning tracks out-of-school rates and crowding.",
     "Children aged 7–14 who can read", f"{F['reading']:.0f}%"),
    ("tune", "Allocation Engine", "Where new teachers, classrooms and redeployed teachers do the most good, and which "
     "classrooms in bad condition to repair before building new ones.",
     "₦100B of repairs: classrooms made safe", f"{F['repaired']:,.0f}"),
    ("balance", "Retention and Gender", "Where children, especially girls, are lost between primary and secondary.",
     "Completion, primary → JSS", "73% → 68%"),
    ("recycling", "Sustainability Targeting", "Where a sustainability curriculum (SDG 12.8) and reusable textbooks "
     "(SDG 12.5) reach the most at-risk learners, and the waste reuse avoids.",
     "Classes equipped · textbooks not reprinted", f"{F['classes']:,.0f} · {F['books'] / 1e6:.1f}M"),
    ("auto_awesome", "Ask Klasora", "An assistant that answers by running Klasora's tools and flags any number "
     "that no tool produced.",
     "Tool trace", "How I got this"),
]
st.html('<div class="l-section" id="features"><h2>Built for every step of education planning</h2>'
        '<div class="l-grid l-g3">' + "".join(
            f'<div class="k-card l-card">{icon(ic)}<h3>{t}</h3><p>{d}</p><div class="l-metric"><span>{mk}</span>'
            f'<b>{mv}</b></div></div>' for ic, t, d, mk, mv in FEAT) + "</div></div>")

# ---- trust ------------------------------------------------------------------------------------------------------
st.html(f"""<div class="l-section" id="methodology"><h2>Every number shows where it came from.<br>Where real data is
missing, we say so.</h2><div class="l-grid l-g3">
<div class="k-card l-card">{icon('source_notes')}<h3>Source on every figure</h3><p>Each figure carries its dataset and
year: UBEC, MICS/UNICEF, the World Bank, NIHSA, Tanzania's BEST and DHS, and the track's own datasets.</p></div>
<div class="k-card l-card">{icon('verified_user')}<h3>Data-quality tags</h3><p>Reported, proxy, modelled, carried forward,
sparse and "no data in source" tags appear beside the figures they describe. Gaps are never filled in silently.</p></div>
<div class="k-card l-card">{icon('compare_arrows')}<h3>Scenarios, not predictions</h3><p>Planners test explicit
trade-offs and assumptions, all editable, rather than trusting a black-box forecast.</p></div>
</div></div>""")

# ---- SDG 12 -----------------------------------------------------------------------------------------------------
st.html(f"""<div class="l-section"><div class="l-band"><div class="k-eyebrow">{icon('all_inclusive')} SDG 12 · Responsible
Consumption and Production</div><h2 style="margin-top:10px">Less waste, and sustainability education where it counts.
</h2><p style="color:var(--k-muted);font-size:17px;margin:0 0 16px 0">Klasora places new classrooms where teachers
already have room, redeploys idle teachers, repairs classrooms before replacing them, and targets reusable textbooks
and sustainability curricula where dropout risk and pressure are highest: {F['gain']:.0%} more priority-weighted reach
than spreading the same budget evenly.</p>
<div class="l-grid l-g3">
<div class="l-sdg"><b>12.5</b><span>Reduce waste through prevention and reuse</span><em>idle capacity first, repair
before build, reusable textbooks</em></div>
<div class="l-sdg"><b>12.8</b><span>Education for sustainable development</span><em>where sustainability curricula
reach the most at-risk learners</em></div>
<div class="l-sdg"><b>12.2</b><span>Efficient use of natural resources</span><em>paper not reprinted, buildings kept
in service</em></div></div></div></div>""")
s1, s2, _ = st.container(key="l_rv_sust").columns([1, 1, 2])
s1.button("Explore Sustainability Targeting", icon=":material/eco:", width="stretch",
          on_click=lambda: st.session_state.update(goto_sust=True), key="l_sust")
if st.session_state.pop("goto_sust", False):
    st.switch_page("views/sustainability_targeting.py")

# ---- scale ------------------------------------------------------------------------------------------------------
st.html(f"""<div class="l-section" id="scale"><h2>Built for Nigeria. Already running in Tanzania.</h2>
<div class="l-grid l-g3">
<div class="k-card l-card">{icon('flag')}<h3>A second country, live</h3><p>Switch Country to Tanzania: the same
Command Centre and optimiser run on its {F['tz_regions']} mainland regions from the government's BEST 2022 statistics,
at Tanzania's own 45:1 standards and in shillings.</p>
<div class="l-metric"><span>Teachers short of 1:45 · now {F['tz_ltr']:.0f}:1</span><b>{F['tz_short']:,.0f}</b></div></div>
<div class="k-card l-card">{icon('dataset')}<h3>Five numbers per area</h3><p>Learners, teachers, classrooms,
out-of-school children and school-age population. Most countries publish these in a school census (EMIS) and in
household surveys (MICS, DHS), so adding a country is a data task, not a rewrite.</p></div>
<div class="k-card l-card">{icon('public')}<h3>203 countries benchmarked</h3><p>The Global Lens places any country
among its peers on the track's four datasets, and the same code runs from country down to district (37 states,
774 LGAs).</p></div>
</div></div>""")

# ---- final CTA + footer -------------------------------------------------------------------------------------------
st.html('<div class="l-section" style="text-align:center"><h2>See where your next teacher, classroom or textbook '
        'should go.</h2></div>')
_, c1, c2, _ = st.container(key="l_rv_cta").columns([1, 1, 1, 1])
c1.button("Explore Klasora", type="primary", on_click=open_app, width="stretch", key="l_open_bottom",
          icon=":material/arrow_forward:", icon_position="right")
c2.link_button("Read the method", f"{REPO}#method-in-brief", icon=":material/menu_book:", width="stretch")
st.html(f"""<div class="l-foot"><span><b style="color:var(--k-gold)">Klasora</b> · Team Future Imagined (Azeez Aremu,
Odusanya Uthman, Kojo Gankui) · 10Alytics Global Hackathon 2026</span><span><a href="{REPO}/blob/main/data/SOURCES.md" target="_blank">Data sources</a>
<a href="{REPO}" target="_blank">GitHub</a><a href="#top">Back to top</a></span></div>""")
