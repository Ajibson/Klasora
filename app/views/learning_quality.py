"""Learning Quality: who can read and do basic maths, by state, sex, location and wealth (MICS 2021)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.maps import choropleth  # noqa: E402
from components.ui import card, chip, compact, grid, icon, kpi, page_header, quality_chip, source_chip, tokens  # noqa: E402

from klasora.global_lens import benchmark  # noqa: E402
from klasora.learning import (ASSOCIATIONS, GROUPS, SKILLS, SOURCE, associations, learning_priority_effect,  # noqa: E402
                              learning_table, national)

tk = tokens()
PLOT = dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=tk["ink"], family="Inter"))
NOBAR = {"displayModeBar": False}

page_header("Learning Quality", [source_chip(SOURCE), chip("Children aged 7–14", "", "child_care")],
            "Being in school is not the same as learning. Which children can read and do basic maths, by state, sex, "
            "location and household wealth, and how that tracks the resources each state has.")

s = learning_table()
R, N = national("reading"), national("numeracy")
lays = benchmark("Nigeria", "Lower-middle income", "lays")
rp, np_ = R["pairs"], N["pairs"]

grid([
    kpi("Children who can read", f"{R['total']:.0f}%", "menu_book", glow=True,
        note=f"about {compact(R['children_without'])} children aged 6–14 cannot (state rates × population, our "
             f"calculation) · {R['lowest'][0]} {R['lowest'][1]:.0f}%, {R['highest'][0]} {R['highest'][1]:.0f}%",
        small=True),
    kpi("Children with basic numeracy", f"{N['total']:.0f}%", "calculate", small=True,
        note=f"{len(N['states_below_10'])} states below 10% · girls {N['female']:.0f}% vs boys {N['male']:.0f}%"),
    kpi("Reading: rural vs urban", f"{rp['urban_vs_rural']['rural']:.0f}% vs {rp['urban_vs_rural']['urban']:.0f}%",
        "landscape", small=True, note=f"{rp['urban_vs_rural']['states']} states reporting both"),
    kpi("Reading: poorest vs richest", f"{rp['richest_vs_poorest']['poorest']:.0f}% vs "
        f"{rp['richest_vs_poorest']['richest']:.0f}%", "payments", small=True,
        note=f"the {rp['richest_vs_poorest']['states']} states that report both groups"),
], cols=4)
st.caption("National figures are population-weighted averages of the 37 published state rates (weights: UBEC 2022 "
           "population aged 6–14), not a published MICS national figure. Gaps compare only states that report both "
           "groups; blank cells in the source are never filled.")

# --- Map + who is left behind --------------------------------------------------------------------------------------
left, right = st.columns([1.5, 1], gap="large")
with left:
    st.subheader("Where children are learning")
    c1, c2 = st.columns([1, 2])
    skill = c1.segmented_control("Skill", list(SKILLS), format_func=lambda k: k.title(), default="reading",
                                 key="lq_skill") or "reading"
    group = c2.selectbox("Children", list(GROUPS), format_func=GROUPS.get, key="lq_group")
    col = f"{skill}_{group}_pct"
    d = s.assign(girls=s[f"{skill}_female_pct"].map("{:.0f}%".format),
                 boys=s[f"{skill}_male_pct"].map("{:.0f}%".format),
                 rural=s[f"{skill}_rural_pct"].map(lambda v: "–" if v != v else f"{v:.0f}%"))
    missing = int(s[col].isna().sum())
    st.plotly_chart(choropleth(d, col, "state", f"{SKILLS[skill]}, {GROUPS[group].lower()} (%)", fmt=".0f",
                               higher_is_worse=False, height=470, zmin=0, zmax=90,
                               hover_cols={"girls": "Girls", "boys": "Boys", "rural": "Rural"}),
                    width="stretch", config=NOBAR, key="lq_map")
    st.caption(f"Share of children aged 7–14 with foundational (Grade 2/3) {skill} skills. Coral = fewest children "
               "learning." + (f" {missing} states have no value for this group in the source (grey)." if missing else ""))
with right:
    st.subheader("Who is being left behind")
    zones = R["by_zone"] if skill == "reading" else N["by_zone"]
    pairs = rp if skill == "reading" else np_
    bars = [(GROUPS["poorest"], pairs["richest_vs_poorest"]["poorest"]), (GROUPS["rural"], pairs["urban_vs_rural"]["rural"]),
            (GROUPS["female"], pairs["female_vs_male"]["female"]), (GROUPS["male"], pairs["female_vs_male"]["male"]),
            (GROUPS["urban"], pairs["urban_vs_rural"]["urban"]), (GROUPS["richest"], pairs["richest_vs_poorest"]["richest"])]
    fig = go.Figure(go.Bar(x=[v for _, v in bars], y=[k for k, _ in bars], orientation="h",
                           marker_color=["#E05252", "#F5B544", "#C3C0FF", "#C3C0FF", "#4CBCAF", "#0D9488"],
                           text=[f"{v:.0f}%" for _, v in bars], textposition="outside",
                           hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
    fig.update_layout(**PLOT, height=270, margin=dict(l=0, r=30, t=10, b=0), showlegend=False,
                      xaxis=dict(visible=False, range=[0, max(v for _, v in bars) * 1.2]),
                      yaxis=dict(color=tk["ink"], autorange="reversed"))
    st.plotly_chart(fig, width="stretch", config=NOBAR, key="lq_groups")
    zone_rows = "".join(f'<div class="k-rank" style="padding:6px 0"><span class="n">{i + 1:02d}</span>'
                        f'<span class="name" style="font-size:14.5px">{z}</span><span class="ratio" style="font-size:15px">'
                        f'{v:.0f}%</span></div>' for i, (z, v) in enumerate(zones.items()))
    card(f'<div class="k-eyebrow">{icon("map")} By zone ({skill})</div>{zone_rows}')
    st.caption("Poorest/richest compare the states that report both; urban/rural likewise. Girls and boys: all 37.")

# --- Learning tracks resources -------------------------------------------------------------------------------------
st.subheader("Learning is lowest where most children are out of school")
a1, a2 = st.columns([1.5, 1], gap="large")
assoc = associations(skill)
with a1:
    x_key = st.segmented_control("Compare with", list(ASSOCIATIONS), format_func=ASSOCIATIONS.get,
                                 default="oos_rate", key="lq_x") or "oos_rate"
    xs = s[x_key] * (100 if x_key in ("oos_rate", "bad_share") else 1)
    show = set(s.nsmallest(5, f"{skill}_total_pct")["unit_name"]) | set(s.nlargest(4, f"{skill}_total_pct")["unit_name"]) \
        | set(s.nlargest(3, "learners")["unit_name"])  # label extremes and the largest states; hover shows all
    fig = go.Figure(go.Scatter(
        x=xs, y=s[f"{skill}_total_pct"], mode="markers+text", customdata=s["unit_name"],
        text=[n if n in show else "" for n in s["unit_name"]], textposition="top center",
        textfont=dict(size=10, color=tk["muted"]),
        marker=dict(size=(s["learners"] / s["learners"].max() * 34 + 8), color=s[f"{skill}_total_pct"],
                    colorscale=[[0, "#E05252"], [0.5, "#F5B544"], [1, "#0D9488"]], cmin=0, cmax=90,
                    line=dict(width=1, color=tk["bg"]), opacity=0.85),
        hovertemplate="%{customdata}: %{y:.0f}% · %{x:.1f}<extra></extra>"))
    fig.update_layout(**PLOT, height=420, margin=dict(l=0, r=0, t=10, b=0), showlegend=False,
                      xaxis=dict(color=tk["muted"], gridcolor=tk["line"], title=ASSOCIATIONS[x_key]
                                 + (" (%)" if x_key in ("oos_rate", "bad_share") else "")),
                      yaxis=dict(color=tk["muted"], gridcolor=tk["line"], title=f"Children with {skill} skills (%)",
                                 ticksuffix="%"))
    st.plotly_chart(fig, width="stretch", config=NOBAR, key="lq_scatter")
    st.caption("Each bubble is a state, sized by public primary enrolment. Learning: MICS 2021; resources: UBEC 2022.")
with a2:
    rows = "".join(
        f'<div class="k-rank" style="padding:8px 0"><span class="n">{icon("trending_down" if r.rho < 0 else "trending_up")}'
        f'</span><span class="name" style="font-size:14.5px">{r.label}</span><span class="ratio k-mono" '
        f'style="font-size:15px">{r.rho:+.2f}</span></div>' for r in assoc.itertuples())
    card(f"""<div class="k-eyebrow">{icon('insights')} Rank correlation with {skill}, 37 states</div>{rows}
<p class="k-note" style="margin:10px 0 0 0">Spearman ρ: −1 = perfectly opposite ranking, +1 = same. These are
associations, not causes: poverty, insecurity and language also differ between states.</p>""")
    strongest = assoc.iloc[0]
    st.html(f"""<div class="k-card glow" style="margin-top:12px"><div class="k-eyebrow">{icon('lightbulb')} What this
means</div><p style="margin:8px 0 0 0">States where fewer children can read are the same states with the most
children out of school ({strongest.label.lower()}, ρ = {strongest.rho:+.2f}) and the most crowded classrooms. Access
and learning fail together, so resources sent for access should also be judged on learning.</p></div>""")

# --- Act on it ---------------------------------------------------------------------------------------------------------
st.subheader("Plan for learning, not just seats")
eff = learning_priority_effect()
b, l_ = eff["balanced"], eff["learning"]
p1, p2 = st.columns([1.6, 1], gap="large")
with p1:
    card(f"""<div class="k-eyebrow">{icon('tune')} Same budget, different priority · ₦500B, 13,000 classrooms</div>
<p style="margin:8px 0 0 0">Switching the optimiser from <b>Balanced</b> to <b>Learning poverty first</b> sends
<b class="k-mono">{b['classrooms_share']:.0%} → {l_['classrooms_share']:.0%}</b> of new classrooms to the
{eff['bottom_n']} states where the fewest children can read, adding
<b class="k-mono">{compact(l_['places_in_low'] - b['places_in_low'])}</b> places there
({compact(b['places_in_low'])} → {compact(l_['places_in_low'])}) for almost the same national total
({compact(b['places_total'])} → {compact(l_['places_total'])}). New teachers already flow to these states
({b['teachers_share']:.0%} of them) because they are the most crowded.</p>
<p class="k-note" style="margin:8px 0 0 0">Bottom {eff['bottom_n']} reading states: {', '.join(eff['bottom_states'])}.
Learning weight γ = 1 on top of the Balanced priority; a policy choice, not data.</p>""")


def _to_planner():
    st.session_state["planner_priority"] = "Learning poverty first"
    st.session_state["lq_go"] = True


if st.session_state.pop("lq_go", False):
    st.switch_page("views/scenario_planner.py")
with p2:
    st.button("Plan with learning poverty first", icon=":material/arrow_forward:", type="primary", width="stretch",
              on_click=_to_planner, key="lq_plan")
    st.html(f"""<div class="k-card" style="margin-top:12px"><div class="k-eyebrow">{icon('public')} Global context ·
provided dataset</div><p style="margin:8px 0 0 0">Nigeria's learning-adjusted years of schooling:
<b class="k-mono">{lays['value']:.1f}</b> vs <b class="k-mono">{lays['peer_median']:.1f}</b> for lower-middle-income
peers. Children get years in school but not the learning those years should bring.</p>
<p style="margin:8px 0 0 0">{quality_chip(lays['quality'])}</p></div>""")

# --- Full table ------------------------------------------------------------------------------------------------------
with st.expander("All states: reading and numeracy by group"):
    cols = {"unit_name": "State", "zone_name": "Zone"}
    for k in SKILLS:
        for g in ("total", "female", "male", "rural", "poorest"):
            cols[f"{k}_{g}_pct"] = f"{k.title()} · {GROUPS[g].lower()}"
    t = s.sort_values("reading_total_pct")[list(cols)].rename(columns=cols)
    st.dataframe(t, hide_index=True, width="stretch",
                 column_config={c: st.column_config.NumberColumn(format="%.0f%%") for c in list(cols.values())[2:]})
    st.download_button("Download (CSV)", t.to_csv(index=False).encode(), "klasora_learning_quality.csv", "text/csv",
                       icon=":material/download:")
    st.caption("Blank = not reported for that group in the source. Values are rounded down in the source.")
