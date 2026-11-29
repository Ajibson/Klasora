import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.common import current_level, gaps  # noqa: E402
from components.maps import choropleth  # noqa: E402
from components.ui import (card, chip, grid, icon, kpi, modelled_chip, num, page_header, quality_chip, ratio,  # noqa: E402
                           source_chip, vintage_chip)

from klasora.config import PARAMS  # noqa: E402
from klasora.global_lens import benchmark  # noqa: E402
from klasora.model.condition import with_condition  # noqa: E402
from klasora.model.gaps import national_summary  # noqa: E402

level = current_level()
g = with_condition(gaps(level), level)
g["bad_share"] = g["classrooms_bad"] / g["classrooms"].where(g["classrooms"] > 0)
state = gaps("state")
nat = national_summary(state)
tau = PARAMS["target_ltr"].value

chips = [chip("Nigeria · state and LGA data", "gold", "flag"), vintage_chip("2022")] + \
    ([modelled_chip("LGA view: modelled data")] if level == "lga" else [])
page_header("Command Centre", chips,
            "Where Nigeria's public primary system is under the most pressure, and where capacity sits idle.")
_sc1, _sc2 = st.columns([4, 1], vertical_alignment="center")
_sc1.caption("This page covers Nigeria: the map needs teachers, classrooms and enrolment by state, which UBEC publishes "
             "for Nigeria. The provided datasets have one row per country (no states, teachers or classrooms), so "
             "other countries are compared in Global Lens.")
if _sc2.button("Other countries", icon=":material/public:", width="stretch", key="cc_other"):
    st.switch_page("views/global_lens.py")

# --- National KPIs (always state-level published data) -------------------------------------------
grid([
    kpi("Out-of-school children (primary age)", f"{nat['oos'] / 1e6:.2f}M", "school",
        note="MICS 2021 state rates × 2022 population aged 6–11",
        foot=[source_chip("MICS 2021 × UBEC 2022")]),
    kpi("Learner-teacher ratio", ratio(nat["ltr"]), "groups", note=f"Policy norm {tau:.0f}:1 (NPE 2013)",
        foot=[source_chip("UBEC Digest 2022")]),
    kpi("Teacher shortage at 1:35", num(state["learners"].sum() / tau - state["teachers"].sum()), "person_alert",
        note="Matches UBEC's published shortage exactly", foot=[source_chip("UBEC 2022/23 audit")]),
    kpi("Completion: primary → JSS", "73% → 68%", "stairs",
        note="Retention proxy 0.93; senior secondary 54%", foot=[source_chip("MICS 2021"), quality_chip("proxy")]),
], cols=4)

# --- Nigeria against its peers (the four provided track datasets) ------------------------------------
_lays = benchmark("Nigeria", "Lower-middle income", "lays")
_gpi = benchmark("Nigeria", "Sub-Saharan Africa", "pri_gpi")
_nf = benchmark("Nigeria", "Lower-middle income", "no_formal_2020")
_ner = benchmark("Nigeria", "Sub-Saharan Africa", "pri_ner")
st.html(f'<div class="k-eyebrow" style="margin:18px 0 8px 0">{icon("public")} Nigeria against its peers · '
        f'provided track datasets</div>')
grid([
    kpi("Learning-adjusted years", f"{_lays['value']:.1f} yrs", small=True,
        note=f"vs {_lays['peer_median']:.1f} lower-middle-income median",
        foot=[quality_chip(_lays["quality"])]),
    kpi("Primary net enrolment", f"{_ner['value']:.0f}%", small=True,
        note=f"vs {_ner['peer_median']:.0f}% Sub-Saharan median",
        foot=[quality_chip(_ner["quality"], _ner["year"])]),
    kpi("Girls per boy, primary", f"{_gpi['value']:.2f}", small=True,
        note=f"vs {_gpi['peer_median']:.2f} Sub-Saharan median; lower than "
             f"{1 - _gpi['share_of_peers_doing_worse']:.0%} of peers",
        foot=[quality_chip(_gpi["quality"], _gpi["year"])]),
    kpi("No formal education", f"{_nf['value']:.0f}%", small=True,
        note=f"2020, down from {_nf['value_2015']:.0f}% in 2015 · vs {_nf['peer_median']:.0f}% lower-middle-income median",
        foot=[quality_chip(_nf["quality"])]),
], cols=4)
_g1, _ = st.columns([1, 3])
if _g1.button("Compare in Global Lens", icon=":material/public:", key="cc_gl"):
    st.switch_page("views/global_lens.py")

# --- Map + priority insight ------------------------------------------------------------------------
METRICS = {
    "Learners/teacher": ("ltr", ".1f", True),
    "Out of school": ("oos", ",.0f", True),
    "OOS rate": ("oos_rate", ".0%", True),
    "Learners/room": ("lcr", ".1f", True),
    "Idle teachers": ("teacher_surplus", ",.0f", False),
    "Bad classrooms": ("bad_share", ".0%", True),
}
if level == "state":
    METRICS.update({
        "Reading": ("reading_total_pct", ".0f", False),
        "Girls/boy": ("pry_gpi", ".2f", False),
        "Flood risk": ("flood_high_risk_lga_share", ".0%", True),
        "Gender gap": ("gender_gap", ".2f", True),
        "Retention risk": ("retention_risk", ".2f", True),
    })
LAYER_HELP = {
    "Learners/teacher": f"Pupils per teacher in public primary schools. Teal is at or better than the "
                        f"{tau:.0f}:1 national norm; amber is crowded; coral is severely crowded (100+).",
    "Out of school": "Number of primary-age children (6–11) not in school. Coral = the most children missing.",
    "OOS rate": "Share of primary-age children (6–11) not in school. Coral = the highest share missing.",
    "Learners/room": "Pupils per classroom in public primary schools. Coral = the most crowded rooms.",
    "Idle teachers": f"Teachers above what the {tau:.0f}:1 norm needs: spare capacity that could be redeployed. "
                     "Teal = the most idle teachers; coral = none to spare.",
    "Bad classrooms": "Share of public classrooms in bad condition (UBEC 2022"
                      + (", JSS" if level == "jss" else "") + "). Repairing one costs about a third of building new "
                      "(assumption), so repair comes before build. Coral = the most classrooms in bad condition."
                      + (" LGA shares are modelled from each state's published share." if level == "lga" else ""),
    "Reading": "Share of children who can read (MICS foundational learning). Coral = the weakest reading.",
    "Girls/boy": "Girls enrolled per boy (1.00 = parity). Coral = the fewest girls per boy.",
    "Flood risk": "Share of the state's LGAs at high flood risk (NIHSA 2026 outlook). Coral = the most exposed.",
    "Gender gap": "Distance from girls = boys in enrolment. Coral = the widest gap.",
    "Retention risk": "Risk of children dropping out between primary and junior secondary. Coral = highest risk.",
}
left, right = st.columns([2.1, 1], gap="large")
with left:
    st.subheader("Classroom stress across Nigeria")
    choice = st.segmented_control("Map layer", list(METRICS), default="Learners/teacher",
                                  label_visibility="collapsed", key="cc_layer") or "Learners/teacher"
    col, fmt, worse = METRICS[choice]
    st.caption(LAYER_HELP[choice])
    d = g.assign(ltr=g["ltr"].clip(upper=150), lcr=g["lcr"].clip(upper=200),
                 modelled_label=g["is_modelled"].map({True: "modelled", False: "published"}))
    if "data_quality_flag" in d:
        d["data_note"] = d["data_quality_flag"].map(
            lambda s: "Enrolment exceeds the 6–11 population: figure may be inflated by over-age pupils or a data "
                      "issue" if isinstance(s, str) and s else "")
    fig = choropleth(d, col, level, choice, fmt=fmt, higher_is_worse=worse, height=540,
                     hover_cols={"state_name": "State", "modelled_label": "Data"} if level == "lga" else None,
                     marks=[(tau, f"{tau:.0f} norm")] if col == "ltr" else None, note_col="data_note",
                     **(dict(zmin=10, zmax=110) if col == "ltr" else {}))  # teal stop lands on 35:1
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption("Teal = well served · coral = most under pressure. Values capped for display (150 learners/teacher). "
               + ("LGA values are modelled from state totals." if level == "lga" else "State values: UBEC 2022."))

with right:
    zones = state.groupby("zone")["oos"].sum().sort_values(ascending=False)
    top_zone, share = zones.index[0], zones.iloc[0] / zones.sum()
    zone_names = {"NW": "North-West", "NE": "North-East", "NC": "North-Central", "SW": "South-West",
                  "SE": "South-East", "SS": "South-South"}
    worst = state.nlargest(2, "stress_score")
    surplus_states = int((state["teacher_surplus"] > 0).sum())
    card(f"""
<div class="k-insight"><div class="k-eyebrow">{icon('light_mode')} Priority insight</div>
<h3>{zone_names[top_zone]} holds {share:.0%} of primary-age out-of-school children.</h3>
<p style="color:var(--k-muted);margin:0 0 14px 0">{worst.iloc[0]['unit_name']} and {worst.iloc[1]['unit_name']} face
the highest stress: crowded classes, many children out of school and wide gender gaps. Learners per teacher:</p>
<div style="display:flex;gap:28px;margin-bottom:12px">
 <div><div class="k-eyebrow" style="color:var(--k-faint)">{worst.iloc[0]['unit_name']}</div>
      <div class="k-mono" style="font-size:30px;font-weight:600">{ratio(worst.iloc[0]['ltr'])}</div></div>
 <div><div class="k-eyebrow" style="color:var(--k-faint)">{worst.iloc[1]['unit_name']}</div>
      <div class="k-mono" style="font-size:30px;font-weight:600">{ratio(worst.iloc[1]['ltr'])}</div></div>
</div>
<p style="color:var(--k-muted);margin:0">Yet <b style="color:var(--k-gold)">{surplus_states} states hold
{num(state['teacher_surplus'].sum())} teachers</b> above the 1:35 norm: idle capacity a national shortage
figure hides.</p></div>""", glow=True)
    if st.button("Plan an allocation", icon=":material/arrow_forward:", type="primary", width="stretch"):
        st.session_state["planner_preset"] = "hope_edu_classrooms_only"
        st.switch_page("views/scenario_planner.py")
    st.caption("Opens the Scenario Planner with the Hope-Edu 13,000-classroom target.")

# --- Five most underserved ---------------------------------------------------------------------------
st.subheader("5 most underserved states")
st.caption(f"Ranked by stress score: average percentile of learners per teacher, learners per classroom, "
           f"out-of-school rate and gender gap (distance from girls = boys in enrolment). Benchmark {tau:.0f}:1. "
           f"⚑ = enrolment above the state's 6–11 population (data note).")
s = state.copy()
s["pressure"] = s["stress_score"]
rows = []
for i, (_, r) in enumerate(s.nlargest(5, "pressure").iterrows(), start=1):
    flag = " ⚑" if r["data_quality_flag"] else ""
    rows.append(f"""<div class="k-rank"><span class="n">{i:02d}</span><span class="name">{r['unit_name']}{flag}</span>
<span class="ratio">{ratio(r['ltr'])}</span><span class="meta">{num(r['overcrowding_teacher_gap'])} teachers short of
1:35 · {num(r['classroom_gap_full'])} classrooms needed if all out-of-school children enrolled ·
{r['oos_rate']:.0%} out of school · girls per boy {r['pry_gpi']:.2f}</span></div>""")
card("".join(rows))
c1, _ = st.columns([1, 3])
if c1.button("Open a state drill-down", icon=":material/travel_explore:"):
    st.session_state["focus_state"] = s.nlargest(1, "pressure").iloc[0]["unit_name"]
    st.switch_page("views/state_drilldown.py")
