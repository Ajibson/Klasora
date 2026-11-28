"""Shared app state: import paths, data level, cached data access."""

from __future__ import annotations

import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parent
for p in (str(ROOT), str(APP)):
    if p not in sys.path:
        sys.path.insert(0, p)

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from klasora.config import PARAMS  # noqa: E402
from klasora.data import available_levels, load_units  # noqa: E402
from klasora.model.gaps import compute_gaps  # noqa: E402

LEVEL_LABELS = {"state": "Primary · states (published)", "lga": "Primary · LGAs (modelled)",
                "jss": "Junior secondary · states (published)"}


def current_level() -> str:
    lvl = st.session_state.get("level", "state")
    return lvl if lvl in available_levels() else "state"


def gaps(level: str) -> pd.DataFrame:
    from klasora.data import DATASETS
    return _gaps(level, DATASETS[level].stat().st_mtime_ns)


@st.cache_data(show_spinner=False)
def _gaps(level: str, mtime_ns: int) -> pd.DataFrame:
    """Cached per data-file version, so a redeploy with new data never serves the old table."""
    return compute_gaps(load_units(level), PARAMS)


def placeholder_params() -> list[str]:
    return [p.label for p in PARAMS.values() if p.status == "PLACEHOLDER"]
