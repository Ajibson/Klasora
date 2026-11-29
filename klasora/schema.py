"""Data contract for processed unit tables (data/processed/state_master.csv, lga_master.csv).

The optimiser, app and agent read only tables that pass `validate_units`.
Every metric column has two companions: `<col>_source` (a source_id in data/SOURCES.md)
and `<col>_vintage` (year or year range as text). Modelled values use a source_id
starting with "modelled:" and set is_modelled=True on the row.
"""

from __future__ import annotations

import pandas as pd

ID_COLUMNS = {
    "unit_id": "Stable ID, e.g. 'NG-KN' for a state or '<state_code>-<lga_code>' for an LGA",
    "unit_name": "Display name",
    "level": "'state' or 'lga'",
    "state_code": "Two-letter state code (ISO 3166-2:NG suffix, FCT = 'FC')",
    "state_name": "State name",
    "zone": "Geopolitical zone: NC, NE, NW, SE, SS, SW",
}

METRIC_COLUMNS = {
    "learners": "Enrolled learners in public primary schools",
    "teachers": "Teachers in public primary schools",
    "classrooms": "Usable classrooms in public primary schools",
    "oos": "Primary-age out-of-school children (count)",
    "primary_age_pop": "Primary-school-age population",
    "access_score": "0-1, higher = better physical access to schools",
}

FLAG_COLUMNS = {
    "is_modelled": "True if any metric on the row is modelled/downscaled rather than published",
}

ZONES = {"NC", "NE", "NW", "SE", "SS", "SW"}  # Nigeria; other countries' zones come from klasora.countries
LEVELS = {"state", "lga"}


def required_columns() -> list[str]:
    cols = list(ID_COLUMNS)
    for c in METRIC_COLUMNS:
        cols += [c, f"{c}_source", f"{c}_vintage"]
    cols += list(FLAG_COLUMNS)
    return cols


class SchemaError(ValueError):
    pass


def validate_units(df: pd.DataFrame) -> pd.DataFrame:
    """Raise SchemaError with every problem found; return the frame with clean dtypes."""
    problems: list[str] = []
    missing = [c for c in required_columns() if c not in df.columns]
    if missing:
        raise SchemaError(f"Missing columns: {missing}")

    if df["unit_id"].duplicated().any():
        problems.append(f"Duplicate unit_id: {df.loc[df['unit_id'].duplicated(), 'unit_id'].tolist()}")
    if not set(df["level"]).issubset(LEVELS):
        problems.append(f"Bad level values: {set(df['level']) - LEVELS}")
    from klasora.countries import all_zones
    allowed = ZONES | all_zones()
    if not set(df["zone"]).issubset(allowed):
        problems.append(f"Bad zone values: {set(df['zone']) - allowed}")

    for c in METRIC_COLUMNS:
        vals = pd.to_numeric(df[c], errors="coerce")
        if vals.isna().any():
            problems.append(f"{c}: non-numeric or missing in {df.loc[vals.isna(), 'unit_id'].tolist()}")
        elif (vals < 0).any():
            problems.append(f"{c}: negative values")
        if df[f"{c}_source"].isna().any() or (df[f"{c}_source"].astype(str).str.strip() == "").any():
            problems.append(f"{c}_source: every value needs a source_id")
    if pd.to_numeric(df["access_score"], errors="coerce").gt(1).any():
        problems.append("access_score must be within 0-1")

    modelled_src = df[[f"{c}_source" for c in METRIC_COLUMNS]].astype(str).apply(
        lambda s: s.str.startswith("modelled:")).any(axis=1)
    if (modelled_src & ~df["is_modelled"].astype(bool)).any():
        problems.append("Rows with modelled sources must have is_modelled=True")

    if problems:
        raise SchemaError("; ".join(problems))

    out = df.copy()
    for c in METRIC_COLUMNS:
        out[c] = pd.to_numeric(out[c]).astype(float)
    out["is_modelled"] = out["is_modelled"].astype(bool)
    return out
