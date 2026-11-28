import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.common import gaps  # noqa: E402
from components.maps import choropleth  # noqa: E402
from components.ui import card, grid, kpi, num, page_header, ratio, source_chip, tokens, vintage_chip  # noqa: E402

s = gaps("state").copy()
page_header("Transition & Retention", [vintage_chip("2021–2022")],
            "Where do children fall away between primary and junior secondary school, and where are girls and "
            "learning furthest behind?")

jss_oos = s["jss_oos"].sum()
grid([
    kpi("Completion: primary → junior secondary", "73% → 68%", "trending_down",
        note="National completion rates (MICS 2021, household survey incl. private schools)",
        foot=[source_chip("MICS 2021 (UNICEF 2023)")]),
    kpi("JSS-age children out of school", f"{jss_oos / 1e6:.2f}M", "person_off",
        note="MICS 2021 state rates × 2022 population aged 12–14 (MICS publishes 3.92M)",
        foot=[source_chip("MICS 2021 × UBEC 2022")]),
    kpi("Public JSS 1 places per P6 completer", f"{s['jss1_enrol_2022'].sum() / s['p6_completed_2021'].sum():.2f}",
        "swap_vert", note="2022 JSS 1 enrolment ÷ 2021 Primary 6 completers, public schools only",
        foot=[source_chip("UBEC Digest 2022 T4.8, T5.1")]),
    kpi("Girls per boy enrolled", f"{s['pry_enrol_female'].sum() / s['pry_enrol_male'].sum():.2f} · "
        f"{s['jss_enrol_female'].sum() / s['jss_enrol_male'].sum():.2f}", "wc", small=True,
        note="Primary · junior secondary, public schools", foot=[source_chip("UBEC Digest 2022 T1.4")]),
], cols=4)

LAYERS = {
    "Completion drop": ("completion_drop_pp", ".0f", True, "Primary minus JSS completion, percentage points"),
    "JSS completion": ("jss_completion_pct", ".0f", False, "Junior secondary completion rate, %"),
    "JSS out of school": ("jss_oos_rate_pct", ".0f", True, "% of children aged 12–14 out of school"),
    "Girls/boy JSS": ("jss_gpi", ".2f", False, "Girls enrolled per boy, public JSS"),
    "Girls/boy primary": ("pry_gpi", ".2f", False, "Girls enrolled per boy, public primary"),
    "Reading": ("reading_total_pct", ".0f", False, "% of children 7–14 with foundational reading"),
}
left, right = st.columns([1.8, 1], gap="large")
with left:
    choice = st.segmented_control("Layer", list(LAYERS), default="Completion drop",
                                  label_visibility="collapsed", key="rt_layer") or "Completion drop"
    col, fmt, worse, desc = LAYERS[choice]
    d = s.assign(pc=s["primary_completion_pct"].astype(int).astype(str) + "% → "
                 + s["jss_completion_pct"].astype(int).astype(str) + "%",
                 jo=s["jss_oos"].map(num))
    st.plotly_chart(choropleth(d, col, "state", choice, fmt=fmt, higher_is_worse=worse, height=500,
                               hover_cols={"pc": "Completion primary → JSS", "jo": "JSS-age out of school"}),
                    width="stretch", config={"displayModeBar": False})
    st.caption(desc + ". Teal = better, coral = worse.")
with right:
    st.markdown("#### Biggest fall-off, primary → JSS")
    top = s.nlargest(6, "completion_drop_pp")
    card("".join(f'<div class="k-rank"><span class="n">{i:02d}</span><span class="name">{r.unit_name}</span>'
                 f'<span class="ratio">−{r.completion_drop_pp:.0f} pp</span><span class="meta">completion '
                 f'{r.primary_completion_pct:.0f}% → {r.jss_completion_pct:.0f}% · {num(r.jss_oos)} JSS-age children '
                 f'out of school</span></div>' for i, r in enumerate(top.itertuples(), start=1)))
    if st.button("Plan junior secondary seats", icon=":material/arrow_forward:", type="primary", width="stretch"):
        st.session_state["level"] = "jss"
        st.switch_page("views/scenario_planner.py")
    st.caption("Opens the Scenario Planner on junior secondary data (JSS enrolment, teachers, classrooms and "
               "out-of-school children by state).")

st.markdown("#### Where does the JSS system run short: teachers or classrooms?")
s["jss_ltr"] = s["jss_enrol"] / s["jss_teachers"]
s["jss_lcr"] = s["jss_enrol"] / s["jss_classrooms"]
c1, c2 = st.columns([1.2, 1], gap="large")
with c1:
    tk = tokens()
    top = s.nlargest(12, "jss_lcr").iloc[::-1]
    fig = go.Figure()
    fig.add_bar(y=top["unit_name"], x=top["jss_lcr"], orientation="h", name="Learners per classroom",
                marker_color="#F5B544", marker_cornerradius=4,
                hovertemplate="%{y}: %{x:.0f} learners per classroom<extra></extra>")
    fig.add_bar(y=top["unit_name"], x=top["jss_ltr"], orientation="h", name="Learners per teacher",
                marker_color="#4CBCAF", marker_cornerradius=4,
                hovertemplate="%{y}: %{x:.0f} learners per teacher<extra></extra>")
    fig.add_vline(x=35, line_dash="dash", line_color=tk["muted"], annotation_text="35 norm",
                  annotation_font_color=tk["muted"])
    fig.update_layout(barmode="group", height=440, margin=dict(l=0, r=10, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h", y=1.06, font=dict(color=tk["ink"])),
                      xaxis=dict(color=tk["muted"], gridcolor=tk["line"]), yaxis=dict(color=tk["ink"]))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
with c2:
    nat_ltr = s["jss_enrol"].sum() / s["jss_teachers"].sum()
    nat_lcr = s["jss_enrol"].sum() / s["jss_classrooms"].sum()
    card(f"""<div class="k-eyebrow">Finding</div>
<h3 style="font-family:'Plus Jakarta Sans';margin:8px 0">Classrooms, not teachers, are the JSS bottleneck.</h3>
<p style="color:var(--k-muted)">Nationally, public JSS has <b class="k-mono">{ratio(nat_ltr)}</b> learners per teacher,
inside the 35 norm, but <b class="k-mono">{ratio(nat_lcr)}</b> learners per classroom, and
{num(s['jss_classrooms_bad'].sum())} of {num(s['jss_classrooms'].sum())} JSS classrooms are in bad condition.
Seats for the {jss_oos / 1e6:.1f}M out-of-school JSS-age children need rooms first.</p>
<p style="margin:0">{source_chip("UBEC Digest 2022 T1.4, T3.3, T6.16")}</p>""", glow=True)

st.markdown("#### Girls and learning, by state")
g = s[["unit_name", "pry_gpi", "jss_gpi", "jss1_enrol_2022_female", "p6_completed_2021_female",
       "reading_female_pct", "reading_male_pct", "numeracy_total_pct"]].copy()
g["girls_jss1_per_p6"] = g["jss1_enrol_2022_female"] / g["p6_completed_2021_female"]
g = g.sort_values("pry_gpi")
st.dataframe(g.rename(columns={"unit_name": "State", "pry_gpi": "Girls per boy (primary)",
                               "jss_gpi": "Girls per boy (JSS)", "girls_jss1_per_p6": "Girls: JSS 1 per P6 completer",
                               "reading_female_pct": "Girls reading %", "reading_male_pct": "Boys reading %",
                               "numeracy_total_pct": "Numeracy %"})
             [["State", "Girls per boy (primary)", "Girls per boy (JSS)", "Girls: JSS 1 per P6 completer",
               "Girls reading %", "Boys reading %", "Numeracy %"]],
             hide_index=True, width="stretch", height=380,
             column_config={c: st.column_config.NumberColumn(format="%.2f") for c in
                            ["Girls per boy (primary)", "Girls per boy (JSS)", "Girls: JSS 1 per P6 completer"]})
st.caption("Sources: UBEC Digest 2022 (enrolment by sex, P6 completers, JSS 1); MICS 2021 via UNICEF Education Fact "
           "Sheets 2023 (foundational reading and numeracy by sex). Public JSS 1 per P6 completer can exceed 1 where "
           "children move from private primary into public JSS.")
