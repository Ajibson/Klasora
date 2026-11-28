"""Shared Streamlit helpers: page setup, data level selection, honest labelling, formatting."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from klasora.config import PARAMS  # noqa: E402
from klasora.data import available_levels  # noqa: E402

STATUS_BADGE = {"SOURCED": "🟢 sourced", "TO_VERIFY": "🟡 citation pending",
                "ASSUMPTION": "🔵 assumption", "PLACEHOLDER": "🔴 placeholder"}


def page(title: str, icon: str = "💡") -> str:
    """Configure the page, draw the header and sidebar level picker; return the active data level."""
    st.set_page_config(page_title=f"Klasora · {title}" if title != "Klasora" else "Klasora",
                       page_icon=icon, layout="wide")
    st.markdown("### 💡 Klasora")
    st.caption("Where every classroom finds its light.")
    level = data_level()
    integrity_banner(level)
    return level


def data_level() -> str:
    levels = available_levels()
    if not levels:
        st.session_state["level"] = "fixture"
        return "fixture"
    labels = {"state": "States (published data)", "lga": "LGAs (modelled drill-down)"}
    choice = st.sidebar.radio("Geography", levels, format_func=lambda k: labels.get(k, k),
                              key="level", help="LGA figures are modelled from state totals.")
    return choice


def integrity_banner(level: str) -> None:
    if level == "fixture":
        st.error("**Development mode: FICTIONAL test data.** Real Nigerian data is still being processed. "
                 "No number on this page describes a real place.", icon="🧪")
        return
    placeholders = [p.label for p in PARAMS.values() if p.status == "PLACEHOLDER"]
    msg = "Results are **scenarios under stated assumptions**, not predictions."
    if level == "lga":
        msg += " LGA figures are **modelled** by downscaling published state totals."
    if placeholders:
        msg += f" Unsourced placeholder inputs: {', '.join(placeholders)}."
    st.info(msg, icon="⚠️")


def fmt_int(x) -> str:
    return "–" if x is None else f"{x:,.0f}"


def fmt_ngn_million(x) -> str:
    if x is None:
        return "–"
    if abs(x) >= 1_000:
        return f"₦{x / 1_000:,.1f}bn"
    return f"₦{x:,.0f}m"


def param_caption(key: str) -> str:
    p = PARAMS[key]
    return f"{STATUS_BADGE[p.status]}. {p.note}".strip()
