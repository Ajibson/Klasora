"""Klasora: Streamlit entry point (overview page)."""

import streamlit as st
from components.common import fmt_int, page

from klasora.config import PARAMS
from klasora.data import load_units
from klasora.model.gaps import compute_gaps, national_summary

level = page("Klasora")

st.markdown(
    "#### Where should the next teachers and classrooms go to reach the most out-of-school children?\n"
    "Klasora finds where out-of-school children are and where teachers and classrooms are scarce or idle. "
    "It then recommends where new teachers and classrooms should go, and where existing teachers can be moved, "
    "for the most impact per naira."
)

gaps = compute_gaps(load_units(level), PARAMS)
s = national_summary(gaps)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Out-of-school children (primary age)", fmt_int(s["oos"]))
c2.metric("Learners per teacher", f"{s['ltr']:.1f}", help=f"Target {PARAMS['target_ltr'].value:.0f}")
c3.metric("Teachers short of target ratio", fmt_int(s["overcrowding_teacher_gap"]),
          help="Teachers needed to bring current learners to the target ratio, summed across units with a gap.")
c4.metric("Surplus teachers (idle capacity)", fmt_int(s["teacher_surplus"]),
          help="Teachers above what current learners need at the target ratio, in units with a surplus.")

st.divider()
left, right = st.columns(2)
with left:
    st.markdown("**🧮 Scenario Builder**: set a budget and policy limits; see where resources go and what they achieve.")
    st.page_link("pages/2_Scenario_Builder.py", label="Open Scenario Builder", icon="🧮")
with right:
    st.markdown("**💬 Ask Klasora**: ask in plain English; the AI agent runs the optimiser and shows its working.")
    st.page_link("pages/4_Ask_Klasora.py", label="Ask Klasora", icon="💬")
left2, right2 = st.columns(2)
with left2:
    st.page_link("pages/1_Map_and_Gaps.py", label="Map of the gaps", icon="🗺️")
    st.page_link("pages/3_Compare.py", label="Compare scenarios side by side", icon="⚖️")
with right2:
    st.page_link("pages/6_Methodology_and_Data.py", label="Methodology, assumptions and data sources", icon="📐")

st.caption("10Analytics Global Hackathon 2026 · SDG 12 Responsible Consumption and Production · Team Future Imagined")
