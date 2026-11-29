import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.common import gaps  # noqa: E402
from components.maps import choropleth, schools_in_state  # noqa: E402
from components.ui import (assumption_chip, card, grid, kpi, modelled_chip, num, page_header, ratio,  # noqa: E402
                           source_chip, tokens, vintage_chip)

from klasora.config import PARAMS  # noqa: E402
from klasora.optimiser.scenarios import ScenarioInput, run_scenario  # noqa: E402

if st.session_state.pop("close_sidebar_on_phone", False):
    # Opened from the sidebar's "Select state": on phones the sidebar overlays the page, so close it.
    st.html("""<script>
if (window.innerWidth <= 768) {
  const b = document.querySelector('[data-testid="stSidebarCollapseButton"] button');
  if (b) b.click();
}
</script>""", unsafe_allow_javascript=True)

state_df = gaps("state")
lga_df = gaps("lga")
names = sorted(state_df["unit_name"])
focus = st.session_state.get("focus_state", "Kano")
sel = st.selectbox("State", names, index=names.index(focus) if focus in names else 0, key="dd_state")
st.session_state["focus_state"] = sel
srow = state_df.set_index("unit_name").loc[sel]
lgas = lga_df[lga_df["state_name"] == sel]

page_header(f"{sel} State · {len(lgas)} LGAs", [vintage_chip("2022"), modelled_chip("LGA figures modelled")],
            "State totals are published (UBEC 2022). LGA figures are modelled by downscaling those totals, so treat "
            "LGA rankings as a planning illustration.")
flag = srow["data_quality_flag"]
if isinstance(flag, str) and flag.strip():  # empty cells are NaN, which is truthy
    st.warning(f"Data note for {sel}: {flag}.", icon=":material/flag:")

grid([
    kpi("Learner-teacher ratio", ratio(srow["ltr"]), "groups", note="Public primary, state total",
        foot=[source_chip("UBEC Digest 2022")]),
    kpi("Teachers short of 1:35", num(srow["overcrowding_teacher_gap"]), "person_alert",
        note=f"{num(srow['teachers'])} teachers for {num(srow['learners'])} learners",
        foot=[source_chip("UBEC Digest 2022")]),
    kpi("Out-of-school children", num(srow["oos"]), "school", note=f"{srow['oos_rate']:.0%} of primary-age children",
        foot=[source_chip("MICS 2021 × UBEC 2022")]),
    kpi("Public primary schools", num(srow["public_primary_schools"]), "location_on",
        note=f"{num(len(schools_in_state(sel)) if schools_in_state(sel) is not None else 0)} geolocated (GRID3)",
        foot=[source_chip("UBEC 2022 · GRID3")]),
], cols=4)
grid([
    kpi("Foundational reading", f"{srow['reading_total_pct']:.0f}%", "menu_book", small=True,
        note=f"girls {srow['reading_female_pct']:.0f}% · boys {srow['reading_male_pct']:.0f}% (ages 7–14)",
        foot=[source_chip("MICS 2021")]),
    kpi("Girls per boy enrolled", f"{srow['pry_gpi']:.2f} · {srow['jss_gpi']:.2f}", "wc", small=True,
        note="primary · junior secondary", foot=[source_chip("UBEC Digest 2022")]),
    kpi("Completion: primary → JSS", f"{srow['primary_completion_pct']:.0f}% → {srow['jss_completion_pct']:.0f}%",
        "stairs", small=True, note=f"{num(srow['jss_oos'])} JSS-age children out of school",
        foot=[source_chip("MICS 2021")]),
    kpi("High flood-risk LGAs", f"{srow['high_risk_lgas_n']:.0f} of {srow['lgas_n']:.0f}", "flood", small=True,
        note="Annual Flood Outlook 2026", foot=[source_chip("NIHSA 2026")]),
], cols=4)

left, right = st.columns([1.7, 1], gap="large")
with left:
    st.markdown(f"#### {sel} LGA map & school locations")
    pts = schools_in_state(sel)
    d = lgas.assign(ltr_show=lgas["ltr"].clip(upper=150), oos_s=lgas["oos"].map(num),
                    sch=lgas["public_primary_schools_grid3"].map(num))
    st.plotly_chart(choropleth(d, "ltr_show", "lga", "Learners per teacher (modelled)", fmt=".1f", height=520,
                               zmin=20, zmax=110, points=pts,
                               marks=[(PARAMS["target_ltr"].value, f"{PARAMS['target_ltr'].value:.0f} norm")],
                               hover_cols={"oos_s": "Out-of-school (modelled)", "sch": "Public primary schools"}),
                    width="stretch", config={"displayModeBar": False})
    st.caption("Dots: public primary schools (GRID3). Teal = well served, coral = most crowded (modelled).")

with right:
    st.markdown("#### Recommended actions")
    budget = st.slider("Budget for this state", 1.0, 100.0, 20.0, 1.0, key="dd_budget", format="₦%.0fB")
    focus_opt = st.segmented_control("Priority", ["Reach out-of-school children", "Balanced"],
                                     default="Balanced", key="dd_prio") or "Balanced"
    mu = 0.0 if focus_opt.startswith("Reach") else PARAMS["quality_weight"].value
    res = run_scenario(ScenarioInput(level="lga", state=sel, budget_ngn_million=budget * 1_000, redeploy=True,
                                     overrides={} if mu == PARAMS["quality_weight"].value else {"quality_weight": mu}))
    a, m = res.allocation, res.metrics
    steps = []
    t = a[a["new_teachers"] > 0].nlargest(3, "new_teachers")
    if len(t):
        steps.append(("Deploy", f"{num(m['new_teachers'])} new teachers",
                      f"mostly to {', '.join(t['unit_name'])}, where classes average "
                      f"{t['ltr_before'].mean():.0f} learners per teacher (modelled)."))
    c = a[a["new_classrooms"] > 0].nlargest(3, "new_classrooms")
    if len(c):
        steps.append(("Build", f"{num(m['new_classrooms'])} classrooms",
                      f"mainly in {', '.join(c['unit_name'])}, creating {num(m['places_created'])} places for "
                      f"out-of-school children."))
    if len(res.flows):
        f = res.flows.sort_values("teachers", ascending=False).iloc[0]
        nm = a.set_index("unit_id")["unit_name"]
        steps.append(("Redeploy", f"{num(m['teachers_redeployed'])} surplus teachers",
                      f"within {sel}, e.g. {num(f.teachers)} from {nm[f.from_unit]} to {nm[f.to_unit]}, before "
                      "new hiring."))
    if not steps:
        steps.append(("Hold", "No allocation", "The budget is too small to fund a teacher or classroom here."))
    card("".join(f'<div class="k-step"><span class="n">{i:02d}</span><div><div class="verb">{v}</div>'
                 f'<div class="big">{b}</div><div style="color:var(--k-muted);font-size:14.5px">{txt}</div></div></div>'
                 for i, (v, b, txt) in enumerate(steps, start=1)))
    st.caption(f"{num(m['learners_to_target'])} existing learners brought to 35:1 · cost "
               f"₦{m['cost_total'] / 1000:,.1f}B · scenario `{res.scenario_id}`")
    st.html(assumption_chip())

st.markdown("#### LGAs by need")
l2, r2 = st.columns([1, 1.3], gap="large")
with l2:
    top = lgas.nlargest(8, "ltr")
    card("".join(f'<div class="k-rank"><span class="n">{i:02d}</span><span class="name">{r.unit_name}</span>'
                 f'<span class="ratio">{ratio(r.ltr)}</span><span class="meta">{num(r.oos)} out-of-school (modelled) · '
                 f'{num(r.overcrowding_teacher_gap)} teachers short</span></div>'
                 for i, r in enumerate(top.itertuples(), start=1)))
with r2:
    bands = [0, 35, 50, 75, 100, np.inf]
    labels = ["≤35", "35–50", "50–75", "75–100", ">100"]
    counts = np.histogram(lgas["ltr"].replace([np.inf], np.nan).dropna(), bins=bands)[0]
    tk = tokens()
    fig = go.Figure(go.Bar(x=labels, y=counts, marker_color=["#0D9488", "#4CBCAF", "#E8C589", "#F5B544", "#E05252"],
                           marker_cornerradius=4, text=counts, textposition="outside",
                           textfont=dict(family="JetBrains Mono", color=tk["ink"]),
                           hovertemplate="%{x} learners per teacher: %{y} LGAs<extra></extra>"))
    fig.update_layout(height=320, margin=dict(l=0, r=0, t=30, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", title=dict(text="Number of LGAs by learners-per-teacher band "
                                                                    "(target ≤ 35)", font=dict(size=14, color=tk["muted"])),
                      xaxis=dict(color=tk["muted"]), yaxis=dict(visible=False))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
