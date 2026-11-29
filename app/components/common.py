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
from klasora.countries import COUNTRIES, country_of, country_params  # noqa: E402
from klasora.data import available_levels, load_units  # noqa: E402
from klasora.model.gaps import compute_gaps  # noqa: E402

LEVEL_LABELS = {"state": "Primary · states (published)", "lga": "Primary · LGAs (modelled)",
                "jss": "Junior secondary · states (published)", "tz_region": "Primary · regions (published)"}


def current_country() -> str:
    c = st.session_state.get("country", "NG")
    return c if c in COUNTRIES else "NG"


def current_level() -> str:
    """The selected data level, always one that belongs to the selected country."""
    levels = [lvl for lvl in COUNTRIES[current_country()]["levels"] if lvl in available_levels()]
    lvl = st.session_state.get("level", levels[0])
    return lvl if lvl in levels else levels[0]


def nigeria_level() -> str:
    """For Nigeria-only pages: the selected Nigerian level, or 'state' when another country is selected."""
    lvl = current_level()
    return lvl if country_of(lvl) == "NG" else "state"


def gaps(level: str) -> pd.DataFrame:
    from klasora.data import DATASETS
    return _gaps(level, DATASETS[level].stat().st_mtime_ns)


@st.cache_data(show_spinner=False)
def _gaps(level: str, mtime_ns: int) -> pd.DataFrame:
    """Cached per data-file version, so a redeploy with new data never serves the old table."""
    return compute_gaps(load_units(level), country_params(level))  # each country's norms


def placeholder_params() -> list[str]:
    return [p.label for p in PARAMS.values() if p.status == "PLACEHOLDER"]
