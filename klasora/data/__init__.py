"""Loaders for processed unit tables."""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from klasora.config import FIXTURES_DIR, PROCESSED_DIR, SYNTHETIC_DIR
from klasora.schema import validate_units

DATASETS = {
    "state": PROCESSED_DIR / "state_master.csv",
    "lga": SYNTHETIC_DIR / "synthetic_lga_master.csv",  # modelled downscaling; see scripts/build_lga.py
    "jss": PROCESSED_DIR / "jss_master.csv",  # junior secondary, state level (published + derived)
    "fixture": FIXTURES_DIR / "units_fixture.csv",
}


def available_levels() -> list[str]:
    return [k for k, p in DATASETS.items() if p.exists() and k != "fixture"]


@lru_cache(maxsize=4)
def load_units(level: str = "state") -> pd.DataFrame:
    path = DATASETS[level]
    if not path.exists():
        raise FileNotFoundError(f"No processed table for level '{level}' at {path}")
    return validate_units(pd.read_csv(path))
