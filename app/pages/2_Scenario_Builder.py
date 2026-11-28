import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/ (for `components`)

import pandas as pd
import streamlit as st
from components.common import fmt_int, fmt_ngn_million, page, param_caption

from klasora.config import PARAMS, PRESETS
from klasora.optimiser.scenarios import ScenarioInput, baseline_comparison, run_scenario

level = page("Scenario Builder", "🧮")
st.header("Scenario Builder")
st.write("Set a budget and policy limits. Klasora decides where new teachers and classrooms go to reach the most "
         "out-of-school children and relieve overcrowded classrooms.")

# --- Controls ----------------------------------------------------------------
sb = st.sidebar
sb.subheader("Scenario")
preset_key = sb.selectbox("Policy preset", ["custom"] + list(PRESETS),
                          format_func=lambda k: "Custom" if k == "custom" else PRESETS[k].label)
preset = PRESETS.get(preset_key)

budget_bn = sb.number_input("Budget (₦ billion)", min_value=0.0, value=500.0, step=50.0,
                            help="Total spend over the planning horizon.")
cap_c = sb.number_input("Max new classrooms", min_value=0, step=500,
                        value=preset.max_classrooms if preset else 13_000)
cap_t = sb.number_input("Max new teachers", min_value=0, step=5_000,
                        value=preset.max_new_teachers if preset else 50_000)
commit = sb.checkbox("Build all of these classrooms (fixed commitment)",
                     value=preset.commit_classrooms if preset else False,
                     help="Klasora then only decides WHERE they go, not whether to build them.")
redeploy = sb.toggle("Redeploy surplus teachers within states", value=False, disabled=(level == "state"),
                     help="Only modelled at LGA level: teachers are employed by states, so moves stay within a state.")

sb.subheader("Policy weights")
quality = sb.slider("Access ↔ quality", 0.0, 1.0, PARAMS["quality_weight"].value, 0.1,
                    help="0 = only create places for out-of-school children. 1 = value relieving overcrowded "
                         "classrooms equally.")
equity = sb.slider("Equity weight (low-access areas)", 0.0, 2.0, PARAMS["equity_weight"].value, 0.25)

with sb.expander("Assumptions"):
    uptake = st.slider("Enrolment uptake per place", 0.3, 1.0, PARAMS["uptake"].value, 0.05)
    st.caption(param_caption("uptake"))
    horizon = st.slider("Planning horizon (years of salary)", 1, 5, int(PARAMS["horizon_years"].value))
    cost_c = st.number_input("Cost per classroom (₦ million)", min_value=0.01,
                             value=float(PARAMS["cost_classroom"].value))
    st.caption(param_caption("cost_classroom"))
    cost_t = st.number_input("Annual cost per teacher (₦ million)", min_value=0.01,
                             value=float(PARAMS["cost_teacher_year"].value))
    st.caption(param_caption("cost_teacher_year"))

overrides = {"quality_weight": quality, "equity_weight": equity, "uptake": uptake, "horizon_years": horizon}
if cost_c != PARAMS["cost_classroom"].value:
    overrides["cost_classroom"] = cost_c
if cost_t != PARAMS["cost_teacher_year"].value:
    overrides["cost_teacher_year"] = cost_t
overrides = {k: v for k, v in overrides.items() if v != PARAMS[k].value}

inp = ScenarioInput(level=level, budget_ngn_million=budget_bn * 1_000, max_classrooms=int(cap_c),
                    max_new_teachers=int(cap_t), redeploy=bool(redeploy), commit_classrooms=bool(commit),
                    overrides=overrides)

try:
    with st.spinner("Optimising…"):
        res = run_scenario(inp)
except (ValueError, RuntimeError) as e:
    st.error(str(e))
    st.stop()

hist = st.session_state.setdefault("scenario_history", [])
if res.scenario_id not in hist:
    hist.append(res.scenario_id)

m = res.metrics

# --- Impact panel --------------------------------------------------------------
st.subheader("Impact")
c1, c2, c3, c4 = st.columns(4)
c1.metric("School places for out-of-school children", fmt_int(m["places_created"]))
ee = m["expected_enrolment"]
c2.metric("Expected extra enrolment", fmt_int(ee["base"]),
          help=f"Range {fmt_int(ee['low'])}–{fmt_int(ee['high'])} for uptake "
               f"{PARAMS['uptake'].low}–{PARAMS['uptake'].high}.")
c3.metric("Learners moved to target class size", fmt_int(m["learners_to_target"]),
          help="Existing learners whose teacher ratio is brought to the target.")
c4.metric("Learners per teacher", f"{m['ltr_after']:.1f}", f"{m['ltr_after'] - m['ltr_before']:+.1f}",
          delta_color="inverse", help=f"Before: {m['ltr_before']:.1f}")

c5, c6, c7, c8 = st.columns(4)
c5.metric("Total cost", fmt_ngn_million(m["cost_total"]),
          help=f"Classrooms {fmt_ngn_million(m['cost_capital'])} · teachers {fmt_ngn_million(m['cost_recurring'])}"
               f" · redeployment {fmt_ngn_million(m['cost_redeploy'])}")
c6.metric("Cost per place", fmt_ngn_million(m["cost_per_place"]) if m["cost_per_place"] else "–")
c7.metric("New teachers · classrooms", f"{fmt_int(m['new_teachers'])} · {fmt_int(m['new_classrooms'])}")
c8.metric("Resource waste avoided", fmt_ngn_million(m["waste_avoided"]),
          help="Spending avoided by using idle classrooms and redeploying surplus teachers instead of buying new.")

for note in res.notes:
    (st.warning if "PLACEHOLDER" in note or "Only" in note else st.info)(note)

# --- Baselines -------------------------------------------------------------------
st.subheader("Klasora vs naive allocation (same teachers and classrooms)")
cmp = baseline_comparison(res)
cmp_display = cmp.rename(columns={"strategy": "Strategy", "places_created": "Places", "expected_enrolment":
                                  "Expected enrolment", "learners_to_target": "Learners to target ratio",
                                  "ltr_after": "Learners/teacher after", "cost_total": "Cost (₦m)",
                                  "cost_per_place": "Cost per place (₦m)"})
st.dataframe(cmp_display, hide_index=True, width="stretch",
             column_config={c: st.column_config.NumberColumn(format="%,.0f") for c in
                            ["Places", "Expected enrolment", "Learners to target ratio", "Cost (₦m)"]}
             | {"Learners/teacher after": st.column_config.NumberColumn(format="%.1f"),
                "Cost per place (₦m)": st.column_config.NumberColumn(format="%.3f")})

# --- Allocation table -------------------------------------------------------------
st.subheader("Where the resources go")
a = res.allocation
show = a[(a["new_teachers"] > 0) | (a["new_classrooms"] > 0) | (a["net_redeployed"] != 0)].copy()
show = show.sort_values("places", ascending=False)
st.caption(f"{len(show)} of {len(a)} units receive resources. Solver: {res.solver_status}. Scenario ID `{res.scenario_id}`.")
cols = {"unit_name": "Unit", "state_name": "State", "new_teachers": "New teachers", "new_classrooms": "New classrooms",
        "net_redeployed": "Teachers redeployed (net)", "places": "Places for OOS children",
        "learners_to_target": "Learners to target ratio", "ltr_before": "Learners/teacher before",
        "ltr_after": "Learners/teacher after", "is_modelled": "Modelled?"}
if level != "lga":
    cols.pop("net_redeployed")
st.dataframe(show[list(cols)].rename(columns=cols), hide_index=True, width="stretch",
             column_config={"Learners/teacher before": st.column_config.NumberColumn(format="%.1f"),
                            "Learners/teacher after": st.column_config.NumberColumn(format="%.1f")})
st.download_button("Download allocation (CSV)", show.to_csv(index=False).encode(), f"klasora_{res.scenario_id}.csv",
                   "text/csv")

if len(res.flows):
    st.subheader("Teacher redeployment (within states)")
    st.dataframe(res.flows, hide_index=True)

with st.expander("Assumptions used in this scenario"):
    st.dataframe(pd.DataFrame(res.assumptions_used()), hide_index=True, width="stretch")
