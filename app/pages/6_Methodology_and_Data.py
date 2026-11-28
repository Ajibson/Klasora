import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/ (for `components`)

import pandas as pd
import streamlit as st
from components.common import STATUS_BADGE, page

from klasora.config import PARAMS
from klasora.data import load_units
from klasora.impact.metrics import METRIC_DEFINITIONS
from klasora.schema import METRIC_COLUMNS

level = page("Methodology & Data", "📐")
st.header("Methodology & Data")

st.subheader("How Klasora decides")
st.markdown("""
Klasora solves an optimisation problem (a mixed-integer linear programme). For every state or LGA it chooses:

- **new teachers** and **new classrooms** to fund,
- **teachers to redeploy** from surplus to deficit areas *within the same state* (LGA level only),
- how many **places for out-of-school children** those resources create, and
- how many **existing overcrowded learners** they bring to the target class size.

It maximises *places for out-of-school children* plus *learners brought to the target ratio* (weighted by the
access ↔ quality slider), subject to the budget, the policy caps, and the rule that every place needs both a
classroom seat and a teacher. Each strategy is scored by the same rules, so Klasora can be compared fairly with
naive allocations at equal cost.

Full formulation: [PLAN.md §d](https://github.com/Ajibson/Klasora/blob/main/PLAN.md).
""")

st.subheader("Parameters")
st.dataframe(pd.DataFrame([{"Parameter": p.label, "Value": p.value, "Unit": p.unit, "Status": STATUS_BADGE[p.status],
                            "Range tested": f"{p.low}–{p.high}" if p.low is not None else "", "Note": p.note}
                           for p in PARAMS.values()]), hide_index=True, width="stretch")

st.subheader("Metric definitions")
st.dataframe(pd.DataFrame([{"Metric": k, "Definition": v} for k, v in METRIC_DEFINITIONS.items()]),
             hide_index=True, width="stretch")

st.subheader("Data sources in use")
units = load_units(level)
rows = []
for c in METRIC_COLUMNS:
    for (src, vint), n in units.groupby([f"{c}_source", f"{c}_vintage"]).size().items():
        rows.append({"Field": c, "Source": str(src), "Vintage": str(vint), "Rows": int(n)})
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
st.caption(f"{int(units['is_modelled'].sum())} of {len(units)} rows contain modelled values. "
           "Full source list: data/SOURCES.md in the repository.")

st.subheader("Limitations")
st.markdown("""
- Single-period model with linear costs; it does not model travel time, insecurity or school-level constraints.
- Enrolment uptake is a single assumed share, varied in sensitivity analysis.
- Overcrowding of *classrooms* for existing learners is reported but not optimised.
- LGA-level figures are modelled from state totals and are a planning illustration, not measurements.
""")
