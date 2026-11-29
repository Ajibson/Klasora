import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.common import gaps  # noqa: E402
from components.maps import choropleth  # noqa: E402
from components.ui import (card, chip, grid, icon, kpi, num, page_header, quality_chip, ratio,  # noqa: E402
                           source_chip, tokens, vintage_chip)

from klasora.global_lens import AGGREGATES, benchmark, gpi_series  # noqa: E402
from klasora.model.scores import RETENTION, retention_risk  # noqa: E402

s = gaps("state").copy()
rr, comp = retention_risk(s)
s["retention_risk_100"] = rr * 100
tk = tokens()


def to_jss_retention():
    st.session_state["level"] = "jss"
    st.session_state["planner_preset"] = "retention_target"


page_header("Retention and Gender", [vintage_chip("2021–2022"), quality_chip("proxy")],
            "Where do children fall away between primary and junior secondary school, and where are girls furthest "
            "behind? Completion rates are MICS 2021; school figures are UBEC 2022.")

grid([
    kpi("Completion: primary → junior secondary", "73% → 68%", "trending_down", glow=True,
        note="Retention proxy 0.93 (68 ÷ 73). Senior secondary completion 54%.",
        foot=[source_chip("MICS 2021 (UNICEF 2023, p.8)"), quality_chip("proxy")]),
    kpi("JSS-age children out of school", f"{s['jss_oos'].sum() / 1e6:.2f}M", "person_off",
        note="MICS 2021 state rates × 2022 population aged 12–14 (MICS publishes 3.92M)",
        foot=[source_chip("MICS 2021 × UBEC 2022")]),
    kpi("Girls per boy enrolled", f"{s['pry_enrol_female'].sum() / s['pry_enrol_male'].sum():.2f} · "
        f"{s['jss_enrol_female'].sum() / s['jss_enrol_male'].sum():.2f}", "wc", small=True,
        note="Public primary · public JSS", foot=[source_chip("UBEC Digest 2022 T1.4")]),
    kpi("Widest gender gap", f"{s.loc[s['pry_gpi'].idxmin(), 'unit_name']} {s['pry_gpi'].min():.2f}", "balance",
        small=True, note="Girls per boy in public primary, lowest state", foot=[source_chip("UBEC Digest 2022 T1.4")]),
], cols=4)

# --- National picture from the provided track datasets ------------------------------------------------
st.markdown("#### The national picture: girls per boy in primary school, Nigeria vs Sub-Saharan Africa")
gl, gr = st.columns([1.6, 1], gap="large")
ng, ssa = gpi_series("Nigeria"), gpi_series(AGGREGATES["Sub-Saharan Africa"])
b_gpi = benchmark("Nigeria", "Sub-Saharan Africa", "pri_gpi")
with gl:
    fig0 = go.Figure()
    fig0.add_scatter(x=ssa["year"], y=ssa["gpi"], mode="lines", name="Sub-Saharan Africa (aggregate)",
                     line=dict(color=tk["muted"], dash="dot", width=1.6),
                     hovertemplate="Sub-Saharan Africa %{x}: %{y:.2f}<extra></extra>")
    fig0.add_scatter(x=ng["year"], y=ng["gpi"], mode="lines+markers", name="Nigeria",
                     line=dict(color="#F5B544", width=2.4), marker=dict(size=6),
                     hovertemplate="Nigeria %{x}: %{y:.2f}<extra></extra>")
    fig0.add_hline(y=1, line_dash="dash", line_color=tk["muted"], annotation_text="parity",
                   annotation_font_color=tk["muted"])
    fig0.update_layout(height=260, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)",
                       plot_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h", y=-0.22, font=dict(color=tk["ink"])),
                       xaxis=dict(color=tk["muted"], showgrid=False),
                       yaxis=dict(color=tk["muted"], gridcolor=tk["line"], range=[0.7, 1.05]))
    st.plotly_chart(fig0, width="stretch", config={"displayModeBar": False})
    st.caption("Girls' ÷ boys' primary net enrolment rate. Provided dataset gender_edu_gap (OWID/UIS); the aggregate "
               "is the provided World Bank Sub-Saharan Africa series. Nigeria's series ends in 2010.")
with gr:
    card(f"""<div class="k-eyebrow">{icon('public')} Why the state view matters</div>
<h3 style="font-family:'Plus Jakarta Sans';margin:8px 0">Nigeria's gender gap did not close.</h3>
<p style="color:var(--k-muted)">Girls' primary enrolment was <b class="k-mono">{ng['gpi'].iloc[0]:.2f}</b> of boys' in
{ng['year'].iloc[0]}, peaked at {ng['gpi'].max():.2f} in {int(ng.loc[ng['gpi'].idxmax(), 'year'])}, and was back to
<b class="k-mono">{b_gpi['value']:.2f}</b> in {b_gpi['year']}, lower than
{1 - b_gpi['share_of_peers_doing_worse']:.0%} of Sub-Saharan countries (median {b_gpi['peer_median']:.2f}). The
provided file has no later Nigerian data and no state breakdown, so the rest of this page uses UBEC 2022 and MICS
2021 to show <b>where</b> the gap sits.</p>
<p style="margin:0">{quality_chip(b_gpi['quality'], b_gpi['year'])} {source_chip("Provided: gender_edu_gap")}</p>""")

left, right = st.columns([1.15, 1], gap="large")
with left:
    st.markdown("#### Primary-to-secondary retention funnel")
    stages = [("Primary completion", 73), ("Junior secondary completion", 68), ("Senior secondary completion", 54)]
    fig = go.Figure(go.Funnel(y=[x[0] for x in stages], x=[x[1] for x in stages], textinfo="value",
                              texttemplate="%{x}%", marker=dict(color=["#4CBCAF", "#E8C589", "#E05252"]),
                              connector=dict(line=dict(color=tk["line"])),
                              hovertemplate="%{y}: %{x}%<extra></extra>"))
    fig.update_layout(height=260, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(color=tk["ink"]), yaxis=dict(color=tk["ink"]))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.html(f'<div style="display:flex;gap:8px;flex-wrap:wrap">{quality_chip("proxy")}'
            f'<span class="k-note" style="color:var(--k-muted)">Completion rates of different age cohorts '
            f'(MICS 2021), not one cohort followed through school. Steepest step: junior → senior secondary '
            f'(−14 pts); primary → junior secondary (−5 pts nationally, up to −16 in Katsina).</span></div>')
with right:
    st.markdown("#### Gender gap in enrolment")
    lvl = st.segmented_control("Level", ["Primary", "Junior secondary"], default="Primary", key="rg_lvl") or "Primary"
    col = "pry_gpi" if lvl == "Primary" else "jss_gpi"
    z = s.groupby("zone")[[f"{'pry' if col == 'pry_gpi' else 'jss'}_enrol_female",
                           f"{'pry' if col == 'pry_gpi' else 'jss'}_enrol_male"]].sum()
    z["gpi"] = z.iloc[:, 0] / z.iloc[:, 1]
    zn = {"NW": "North-West", "NE": "North-East", "NC": "North-Central", "SW": "South-West", "SE": "South-East",
          "SS": "South-South"}
    z = z.sort_values("gpi")
    fig2 = go.Figure(go.Bar(y=[zn[i] for i in z.index], x=z["gpi"], orientation="h", marker_cornerradius=4,
                            marker_color=["#E05252" if v < 0.9 else "#F5B544" if v < 0.98 else "#4CBCAF" for v in z["gpi"]],
                            text=[f"{v:.2f}" for v in z["gpi"]], textposition="outside",
                            hovertemplate="%{y}: %{x:.2f} girls per boy<extra></extra>"))
    fig2.add_vline(x=1, line_dash="dash", line_color=tk["muted"], annotation_text="parity",
                   annotation_font_color=tk["muted"])
    fig2.update_layout(height=250, margin=dict(l=0, r=30, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)",
                       plot_bgcolor="rgba(0,0,0,0)", xaxis=dict(range=[0.6, 1.2], color=tk["muted"],
                                                                gridcolor=tk["line"]), yaxis=dict(color=tk["ink"]))
    st.plotly_chart(fig2, width="stretch", config={"displayModeBar": False})
    st.caption(f"Girls enrolled per boy, public {lvl.lower()} schools, by zone (UBEC 2022). Below 1 = fewer girls. "
               "Public schools only; gross enrolment, not net.")

st.markdown("#### States ranked by retention risk")
st.caption("Index 0–100 = average percentile across the 37 states of: " + ", ".join(RETENTION.values())
           + ". Gender gap = average distance from parity in public primary and JSS enrolment. ⚑ = enrolment above the "
             "state's 6–11 population (data note).")
r = s.assign(flag=s["data_quality_flag"].fillna("").map(lambda x: "⚑" if x else "")).sort_values(
    "retention_risk_100", ascending=False)
st.dataframe(r[["unit_name", "flag", "retention_risk_100", "completion_drop_pp", "jss_oos_rate_pct", "pry_gpi",
                "jss_gpi", "oos_rate", "ltr"]].rename(columns={
    "unit_name": "State", "flag": "", "retention_risk_100": "Retention risk", "completion_drop_pp": "Completion drop (pts)",
    "jss_oos_rate_pct": "JSS out-of-school %", "pry_gpi": "Girls/boy primary", "jss_gpi": "Girls/boy JSS",
    "oos_rate": "Primary OOS rate", "ltr": "Learners/teacher"}),
    hide_index=True, width="stretch", height=380,
    column_config={"Retention risk": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f"),
                   "Girls/boy primary": st.column_config.NumberColumn(format="%.2f"),
                   "Girls/boy JSS": st.column_config.NumberColumn(format="%.2f"),
                   "Primary OOS rate": st.column_config.NumberColumn(format="%.2f"),
                   "Learners/teacher": st.column_config.NumberColumn(format="%.1f")})

m1, m2 = st.columns([1.6, 1], gap="large")
with m1:
    st.plotly_chart(choropleth(s.assign(ltr=s["ltr"]), "retention_risk_100", "state", "Retention risk (0–100)",
                               fmt=".0f", height=420,
                               hover_cols={"completion_drop_pp": "Completion drop (pts)", "pry_gpi": "Girls/boy primary"}),
                    width="stretch", config={"displayModeBar": False})
with m2:
    nat_ltr = s["jss_enrol"].sum() / s["jss_teachers"].sum()
    nat_lcr = s["jss_enrol"].sum() / s["jss_classrooms"].sum()
    card(f"""<div class="k-eyebrow">{icon('lightbulb')} Finding</div>
<h3 style="font-family:'Plus Jakarta Sans';margin:8px 0">Junior secondary is short of classrooms, not teachers.</h3>
<p style="color:var(--k-muted)">Public JSS has <b class="k-mono">{ratio(nat_ltr)}</b> learners per teacher, inside the
35 norm, but <b class="k-mono">{ratio(nat_lcr)}</b> per classroom; {num(s['jss_classrooms_bad'].sum())} of
{num(s['jss_classrooms'].sum())} JSS classrooms are in bad condition.</p>
<p style="margin:0">{source_chip("UBEC Digest 2022 T1.4, T3.3, T6.16")}</p>""", glow=True)
    st.button("Model retention gains in the Scenario Planner", icon=":material/arrow_forward:", type="primary",
              width="stretch", on_click=to_jss_retention, key="rg_go")
    if st.session_state.get("planner_preset") == "retention_target" and st.session_state.get("level") == "jss":
        st.switch_page("views/scenario_planner.py")
    st.caption("Opens the planner on junior secondary data with the retention-target preset: JSS seats weighted "
               "toward high-risk states.")
st.html(f'<p class="k-note">{chip("Public JSS 1 per P6 completer", "", "swap_vert")} national '
        f'{s["jss1_enrol_2022"].sum() / s["p6_completed_2021"].sum():.2f} (UBEC 2022 T4.8 ÷ T5.1): can exceed 1 '
        f'where children move from private primary into public JSS, so it is shown for context only.</p>')
