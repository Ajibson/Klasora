import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/ (for `components`)

import pandas as pd
import plotly.express as px
import streamlit as st
from components.common import fmt_int, fmt_ngn_million, page

from klasora.config import PARAMS
from klasora.optimiser.scenarios import ScenarioInput, run_scenario

# Categorical slots in fixed order (dataviz reference palette: blue, orange, aqua)
SLOT_COLORS = ["#2370cd", "#e8a33d", "#1ba7a0"]

level = page("Compare Scenarios", "⚖️")
st.header("Compare scenarios")
st.write("Set up two or three options side by side. Every option is scored by the same rules; differences are "
         "shown against option A.")

DEFAULTS = [
    dict(name="A · Hope-Edu classrooms only", budget=108.0, classrooms=13_000, teachers=0, commit=True,
         redeploy=False, quality=PARAMS["quality_weight"].value),
    dict(name="B · Classrooms + teachers (₦500bn)", budget=500.0, classrooms=13_000, teachers=194_876, commit=True,
         redeploy=False, quality=PARAMS["quality_weight"].value),
    dict(name="C · Classrooms + redeployment", budget=120.0, classrooms=13_000, teachers=0, commit=True,
         redeploy=True, quality=PARAMS["quality_weight"].value),
]

n = st.radio("Number of options", [2, 3], index=1, horizontal=True)
cols = st.columns(n)
inputs = []
for i in range(n):
    d = DEFAULTS[i]
    with cols[i].container(border=True):
        name = st.text_input("Name", d["name"], key=f"name{i}")
        budget = st.number_input("Budget (₦ billion)", 0.0, value=d["budget"], step=10.0, key=f"b{i}")
        c = st.number_input("Max new classrooms", 0, value=d["classrooms"], step=500, key=f"c{i}")
        t = st.number_input("Max new teachers", 0, value=d["teachers"], step=5_000, key=f"t{i}")
        commit = st.checkbox("Build all classrooms", d["commit"], key=f"k{i}")
        redeploy = st.checkbox("Redeploy within states", d["redeploy"] and level == "lga", key=f"r{i}",
                               disabled=level != "lga", help="Available at LGA level only.")
        quality = st.slider("Access ↔ quality", 0.0, 1.0, d["quality"], 0.1, key=f"q{i}")
        ov = {"quality_weight": quality} if quality != PARAMS["quality_weight"].value else {}
        inputs.append((name, ScenarioInput(level=level, budget_ngn_million=budget * 1_000, max_classrooms=int(c),
                                           max_new_teachers=int(t), commit_classrooms=commit,
                                           redeploy=redeploy, overrides=ov)))

rows, errors = [], []
for name, inp in inputs:
    try:
        r = run_scenario(inp)
    except (ValueError, RuntimeError) as e:
        errors.append(f"**{name}**: {e}")
        continue
    m = r.metrics
    rows.append({"Option": name, "New classrooms": m["new_classrooms"], "New teachers": m["new_teachers"],
                 "Teachers redeployed": m["teachers_redeployed"], "Places for OOS children": m["places_created"],
                 "Expected enrolment": m["expected_enrolment"]["base"],
                 "Learners to target ratio": m["learners_to_target"], "Learners/teacher after": m["ltr_after"],
                 "Total cost (₦m)": m["cost_total"], "Cost per place (₦m)": m["cost_per_place"],
                 "Waste avoided (₦m)": m["waste_avoided"], "Scenario ID": r.scenario_id})
for e in errors:
    st.error(e)
if not rows:
    st.stop()

df = pd.DataFrame(rows)
st.subheader("Side by side")
# Keep the transposed table purely numeric (Arrow needs one type per column); IDs go in a caption.
st.dataframe(df.drop(columns="Scenario ID").set_index("Option").T.astype(float), width="stretch",
             column_config={c: st.column_config.NumberColumn(format="%,.1f") for c in df["Option"]})
st.caption("Scenario IDs: " + " · ".join(f"{o} `{s}`" for o, s in zip(df["Option"], df["Scenario ID"])))

if len(df) > 1:
    st.subheader(f"Difference from {df.iloc[0]['Option']}")
    base = df.iloc[0]
    deltas = st.columns(len(df) - 1)
    for j, (_, r) in enumerate(df.iloc[1:].iterrows()):
        with deltas[j].container(border=True):
            st.markdown(f"**{r['Option']}**")
            st.metric("Places for OOS children", fmt_int(r["Places for OOS children"]),
                      f"{r['Places for OOS children'] - base['Places for OOS children']:+,.0f}")
            st.metric("Learners to target ratio", fmt_int(r["Learners to target ratio"]),
                      f"{r['Learners to target ratio'] - base['Learners to target ratio']:+,.0f}")
            st.metric("Total cost", fmt_ngn_million(r["Total cost (₦m)"]),
                      f"{(r['Total cost (₦m)'] - base['Total cost (₦m)']) / 1000:+,.1f}bn", delta_color="inverse")

st.subheader("Children reached per option")
long = df.melt(id_vars="Option", value_vars=["Places for OOS children", "Learners to target ratio"],
               var_name="Measure", value_name="Children")
for measure in ["Places for OOS children", "Learners to target ratio"]:
    sub = long[long["Measure"] == measure]
    fig = px.bar(sub, x="Children", y="Option", orientation="h", color="Option",
                 color_discrete_sequence=SLOT_COLORS, title=measure,
                 hover_data={"Option": False, "Children": ":,.0f", "Measure": False})
    fig.update_traces(marker_cornerradius=4, width=0.55)
    fig.update_layout(height=90 + 45 * len(sub), showlegend=False, margin=dict(l=0, r=10, t=40, b=0),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      xaxis=dict(tickformat=",.0f", gridcolor="#E6E0D4", title=None), yaxis=dict(title=None))
    st.plotly_chart(fig, width="stretch")

st.caption("Places are school places filled by currently out-of-school children; 'learners to target ratio' counts "
           "existing learners whose class is brought to 35 per teacher. These are scenarios under stated "
           "assumptions (see Methodology), not predictions.")
