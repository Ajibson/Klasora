"""Klasora: Streamlit entry point."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st  # noqa: E402

from klasora.data import available_levels  # noqa: E402

st.set_page_config(page_title="Klasora", page_icon="💡", layout="wide")

st.title("Klasora")
st.caption("Where every classroom finds its light.")

st.markdown(
    "Klasora finds where out-of-school children are, where teachers and classrooms are scarce or idle, "
    "and recommends where Nigeria's next teachers and classrooms should go for the most impact per naira."
)

levels = available_levels()
if not levels:
    st.info("Data pipeline in progress: processed datasets are not available yet.")
else:
    st.success(f"Datasets loaded: {', '.join(levels)}")

st.warning(
    "All results are **scenarios under stated assumptions**, not predictions. "
    "Figures marked *modelled* are estimated from published state-level aggregates.",
    icon="⚠️",
)
