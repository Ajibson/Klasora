import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json  # noqa: E402

import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.common import current_level, gaps  # noqa: E402
from components.maps import choropleth  # noqa: E402
from components.ui import (card, chip, grid, icon, kpi, modelled_chip, num, page_header, quality_chip, ratio,  # noqa: E402
                           source_chip, vintage_chip)

from klasora.config import PROCESSED_DIR  # noqa: E402
from klasora.countries import country, country_params, zone_names  # noqa: E402
from klasora.global_lens import benchmark, find_country  # noqa: E402
from klasora.model.condition import with_condition  # noqa: E402
from klasora.model.gaps import national_summary  # noqa: E402

level = current_level()
C = country(level)
NG = C["code"] == "NG"
g = gaps(level)
if NG:
    g = with_condition(g, level)
    g["bad_share"] = g["classrooms_bad"] / g["classrooms"].where(g["classrooms"] > 0)
state = gaps(C["primary_level"])
nat = national_summary(state)
P = country_params(level)
tau, tau_c = P["target_ltr"].value, P["target_lcr"].value
UNIT, UNITS = C["unit"], C["units"]

chips = [chip(f"{C['short']} · {UNIT} " + ("and LGA data" if NG else "data"), "gold", "flag"), vintage_chip("2022")] + \
    ([modelled_chip("LGA view: modelled data")] if level == "lga" else [])
page_header("Command Centre", chips,
            f"Where {C['short']}'s public primary system is under the most pressure, and where capacity sits idle.")
_sc1, _sc2 = st.columns([4, 1], vertical_alignment="center")
if NG:
    _sc1.caption("This page covers Nigeria: the map needs teachers, classrooms and enrolment by state, which UBEC "
                 "publishes. Switch Country in the sidebar for Tanzania; other countries are compared in Global Lens.")
else:
    _sc1.caption("Tanzania Mainland, government primary schools: enrolment, teachers and classrooms by region from BEST "
                 "2022 (PO-RALG); out-of-school children from DHS 2022 attendance. Standards: 45 pupils per teacher and "
                 "per classroom (BEST 2022).")
if _sc2.button("Other countries", icon=":material/public:", width="stretch", key="cc_other"):
    st.switch_page("views/global_lens.py")

# --- National KPIs (always the country's published first-level data) ------------------------------------------------
if NG:
    grid([
        kpi("Out-of-school children (primary age)", f"{nat['oos'] / 1e6:.2f}M", "school",
            note="MICS 2021 state rates × 2022 population aged 6–11",
            foot=[source_chip("MICS 2021 × UBEC 2022")]),
        kpi("Learner-teacher ratio", ratio(nat["ltr"]), "groups", note=f"Policy norm {tau:.0f}:1 (NPE 2013)",
            foot=[source_chip("UBEC Digest 2022")]),
        kpi(f"Teacher shortage at 1:{tau:.0f}", num(state["learners"].sum() / tau - state["teachers"].sum()),
            "person_alert", note="Matches UBEC's published shortage exactly", foot=[source_chip("UBEC 2022/23 audit")]),
        kpi("Completion: primary → JSS", "73% → 68%", "stairs",
            note="Retention proxy 0.93; senior secondary 54%", foot=[source_chip("MICS 2021"), quality_chip("proxy")]),
    ], cols=4)
else:
    chk = json.loads((PROCESSED_DIR / "tz_region_master_checks.json").read_text())
    grid([
        kpi("Out-of-school children (primary age)", f"{nat['oos'] / 1e6:.2f}M", "school",
            note=f"DHS 2022 regional attendance × 2022 population aged {C['school_age']}. BEST's enrolment records "
                 f"imply far fewer (net enrolment {chk['best_admin_ner_2022_pct']}%)",
            foot=[source_chip("DHS 2022 × BEST 2022")]),
        kpi("Learner-teacher ratio", ratio(nat["ltr"]), "groups", note=f"Standard {tau:.0f}:1 (BEST 2022)",
            foot=[source_chip("BEST 2022 T2.30")]),
        kpi(f"Teacher shortage at 1:{tau:.0f}", num(state["learners"].sum() / tau - state["teachers"].sum()),
            "person_alert", note="Net, government primary schools", foot=[source_chip("BEST 2022")]),
        kpi("Learners per classroom", ratio(nat["lcr"]), "meeting_room",
            note=f"Standard {tau_c:.0f}:1 (BEST 2022)", foot=[source_chip("BEST 2022 T2.36")]),
    ], cols=4)

# --- The country against its peers (the four provided track datasets) ------------------------------------------------
ent = C["benchmark_entity"]
inc = find_country(ent)["income"]
inc_group = {"Low income": "Low income", "Lower middle income": "Lower-middle income"}.get(inc, "World (all countries)")
inc_label = {"Low income": "low-income", "Lower-middle income": "lower-middle-income"}.get(inc_group, "world")
_lays = benchmark(ent, inc_group, "lays")
_gpi = benchmark(ent, "Sub-Saharan Africa", "pri_gpi")
_nf = benchmark(ent, inc_group, "no_formal_2020")
_ner = benchmark(ent, "Sub-Saharan Africa", "pri_ner")
st.html(f'<div class="k-eyebrow" style="margin:18px 0 8px 0">{icon("public")} {C["short"]} against its peers · '
        f'provided track datasets</div>')
grid([
    kpi("Learning-adjusted years", f"{_lays['value']:.1f} yrs", small=True,
        note=f"vs {_lays['peer_median']:.1f} {inc_label} median", foot=[quality_chip(_lays["quality"])]),
    kpi("Primary net enrolment", f"{_ner['value']:.0f}%", small=True,
        note=f"vs {_ner['peer_median']:.0f}% Sub-Saharan median", foot=[quality_chip(_ner["quality"], _ner["year"])]),
    kpi("Girls per boy, primary", f"{_gpi['value']:.2f}", small=True,
        note=f"vs {_gpi['peer_median']:.2f} Sub-Saharan median; "
             + (f"lower than {1 - _gpi['share_of_peers_doing_worse']:.0%} of peers" if _gpi['value'] < 1
                else "at or above parity"),
        foot=[quality_chip(_gpi["quality"], _gpi["year"])]),
    kpi("No formal education", f"{_nf['value']:.0f}%", small=True,
        note=(f"2020, down from {_nf['value_2015']:.0f}% in 2015 · " if _nf.get("value_2015") else "2020 · ")
        + f"vs {_nf['peer_median']:.0f}% {inc_label} median", foot=[quality_chip(_nf["quality"])]),
], cols=4)
_g1, _ = st.columns([1, 3])
if _g1.button("Compare in Global Lens", icon=":material/public:", key="cc_gl"):
    st.session_state["gl_focus"] = ent
    st.switch_page("views/global_lens.py")

# --- Map + priority insight ------------------------------------------------------------------------
METRICS = {
    "Learners/teacher": ("ltr", ".1f", True),
    "Out of school": ("oos", ",.0f", True),
    "OOS rate": ("oos_rate", ".0%", True),
    "Learners/room": ("lcr", ".1f", True),
    "Idle teachers": ("teacher_surplus", ",.0f", False),
}
if NG:
    METRICS["Bad classrooms"] = ("bad_share", ".0%", True)
if level == "state":
    METRICS.update({
        "Reading": ("reading_total_pct", ".0f", False),
        "Girls/boy": ("pry_gpi", ".2f", False),
        "Flood risk": ("flood_high_risk_lga_share", ".0%", True),
        "Gender gap": ("gender_gap", ".2f", True),
        "Retention risk": ("retention_risk", ".2f", True),
    })
elif not NG:
    METRICS.update({"Girls/boy": ("pry_gpi", ".2f", False), "Gender gap": ("gender_gap", ".2f", True)})
SRC = "UBEC 2022" if NG else "BEST 2022"
LAYER_HELP = {
    "Learners/teacher": f"Pupils per teacher in public primary schools. Teal is at or better than the "
                        f"{tau:.0f}:1 standard; amber is crowded; coral is severely crowded.",
    "Out of school": f"Number of primary-age children ({C['school_age']}) not in school. Coral = the most children "
                     "missing.",
    "OOS rate": f"Share of primary-age children ({C['school_age']}) not in school. Coral = the highest share missing.",
    "Learners/room": f"Pupils per classroom in public primary schools (standard {tau_c:.0f}). Coral = the most crowded "
                     "rooms.",
    "Idle teachers": f"Teachers above what the {tau:.0f}:1 standard needs: spare capacity that could be redeployed. "
                     "Teal = the most idle teachers; coral = none to spare.",
    "Bad classrooms": "Share of public classrooms in bad condition (UBEC 2022"
                      + (", JSS" if level == "jss" else "") + "). Repairing one costs about a third of building new "
                      "(assumption), so repair comes before build. Coral = the most classrooms in bad condition."
                      + (" LGA shares are modelled from each state's published share." if level == "lga" else ""),
    "Reading": "Share of children who can read (MICS foundational learning). Coral = the weakest reading.",
    "Girls/boy": f"Girls enrolled per boy (1.00 = parity; {SRC}). Coral = the fewest girls per boy.",
    "Flood risk": "Share of the state's LGAs at high flood risk (NIHSA 2026 outlook). Coral = the most exposed.",
    "Gender gap": "Distance from girls = boys in enrolment. Coral = the widest gap.",
    "Retention risk": "Risk of children dropping out between primary and junior secondary. Coral = highest risk.",
}
left, right = st.columns([2.1, 1], gap="large")
with left:
    st.subheader(f"Classroom stress across {C['short']}")
    choice = st.segmented_control("Map layer", list(METRICS), default="Learners/teacher",
                                  label_visibility="collapsed", key=f"cc_layer_{C['code']}") or "Learners/teacher"
    col, fmt, worse = METRICS[choice]
    st.caption(LAYER_HELP[choice])
    d = g.assign(ltr=g["ltr"].clip(upper=150), lcr=g["lcr"].clip(upper=200),
                 modelled_label=g["is_modelled"].map({True: "modelled", False: "published"}))
    if NG and "data_quality_flag" in d:
        d["data_note"] = d["data_quality_flag"].map(
            lambda s: "Enrolment exceeds the 6–11 population: figure may be inflated by over-age pupils or a data "
                      "issue" if isinstance(s, str) and s else "")
    fig = choropleth(d, col, level, choice, fmt=fmt, higher_is_worse=worse, height=540,
                     hover_cols={"state_name": "State", "modelled_label": "Data"} if level == "lga" else None,
                     marks=[(tau, f"{tau:.0f} norm")] if col == "ltr" else None,
                     note_col="data_note" if "data_note" in d else None,
                     **(dict(zmin=tau - 25, zmax=tau + 75) if col == "ltr" else {}))  # teal stop lands on the norm
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption("Teal = well served · coral = most under pressure. Values capped for display (150 learners/teacher). "
               + ("LGA values are modelled from state totals." if level == "lga" else f"{UNIT.title()} values: {SRC}."))

with right:
    zones = state.groupby("zone")["oos"].sum().sort_values(ascending=False)
    top_zone, share = zones.index[0], zones.iloc[0] / zones.sum()
    worst = state.nlargest(2, "stress_score")
    surplus_n = int((state["teacher_surplus"] > 0).sum())
    zname = zone_names(level)[top_zone] + ("" if NG else " zone")
    surplus_line = (f"Yet <b style=\"color:var(--k-gold)\">{surplus_n} {UNITS if surplus_n != 1 else UNIT} hold "
                    f"{num(state['teacher_surplus'].sum())} teachers</b> above the 1:{tau:.0f} norm: idle capacity a "
                    "national shortage figure hides." if surplus_n else
                    f"No {UNIT} has teachers above the 1:{tau:.0f} standard: every {UNIT} needs more.")
    card(f"""
<div class="k-insight"><div class="k-eyebrow">{icon('light_mode')} Priority insight</div>
<h3>{zname} holds {share:.0%} of primary-age out-of-school children.</h3>
<p style="color:var(--k-muted);margin:0 0 14px 0">{worst.iloc[0]['unit_name']} and {worst.iloc[1]['unit_name']} face
the highest stress: crowded classes, many children out of school and wide gender gaps. Learners per teacher:</p>
<div style="display:flex;gap:28px;margin-bottom:12px">
 <div><div class="k-eyebrow" style="color:var(--k-faint)">{worst.iloc[0]['unit_name']}</div>
      <div class="k-mono" style="font-size:30px;font-weight:600">{ratio(worst.iloc[0]['ltr'])}</div></div>
 <div><div class="k-eyebrow" style="color:var(--k-faint)">{worst.iloc[1]['unit_name']}</div>
      <div class="k-mono" style="font-size:30px;font-weight:600">{ratio(worst.iloc[1]['ltr'])}</div></div>
</div>
<p style="color:var(--k-muted);margin:0">{surplus_line}</p></div>""", glow=True)
    if st.button("Plan an allocation", icon=":material/arrow_forward:", type="primary", width="stretch"):
        if NG:
            st.session_state["planner_preset"] = "hope_edu_classrooms_only"
        st.switch_page("views/scenario_planner.py")
    st.caption("Opens the Scenario Planner with the Hope-Edu 13,000-classroom target." if NG else
               f"Opens the Scenario Planner for {C['short']}, in shillings and at the 45:1 standards.")

# --- Five most underserved ---------------------------------------------------------------------------
st.subheader(f"5 most underserved {UNITS}")
st.caption(f"Ranked by stress score: average percentile of learners per teacher, learners per classroom, "
           f"out-of-school rate and gender gap (distance from girls = boys in enrolment). Benchmark {tau:.0f}:1."
           + (" ⚑ = enrolment above the state's 6–11 population (data note)." if NG else ""))
s = state.copy()
s["pressure"] = s["stress_score"]
rows = []
for i, (_, r) in enumerate(s.nlargest(5, "pressure").iterrows(), start=1):
    flag = " ⚑" if NG and r["data_quality_flag"] else ""
    rows.append(f"""<div class="k-rank"><span class="n">{i:02d}</span><span class="name">{r['unit_name']}{flag}</span>
<span class="ratio">{ratio(r['ltr'])}</span><span class="meta">{num(r['overcrowding_teacher_gap'])} teachers short of
1:{tau:.0f} · {num(r['classroom_gap_full'])} classrooms needed if all out-of-school children enrolled ·
{r['oos_rate']:.0%} out of school · girls per boy {r['pry_gpi']:.2f}</span></div>""")
card("".join(rows))
if NG:
    c1, _ = st.columns([1, 3])
    if c1.button("Open a state drill-down", icon=":material/travel_explore:"):
        st.session_state["focus_state"] = s.nlargest(1, "pressure").iloc[0]["unit_name"]
        st.switch_page("views/state_drilldown.py")
