import pandas as pd
import pytest

from klasora.config import PARAMS, with_overrides
from klasora.data import load_units
from klasora.schema import SchemaError, validate_units


def test_fixture_passes_schema():
    df = load_units("fixture")
    assert len(df) == 6
    assert df["learners"].dtype == float


def test_missing_source_rejected():
    df = load_units("fixture").copy()
    df.loc[0, "oos_source"] = ""
    with pytest.raises(SchemaError, match="oos_source"):
        validate_units(df)


def test_modelled_source_requires_flag():
    df = load_units("fixture").copy()
    df.loc[0, "teachers_source"] = "modelled:downscale_v1"
    with pytest.raises(SchemaError, match="is_modelled"):
        validate_units(df)


def test_negative_rejected():
    df = load_units("fixture").copy()
    df.loc[1, "teachers"] = -5
    with pytest.raises(SchemaError, match="negative"):
        validate_units(df)


def test_overrides_mark_assumption():
    p = with_overrides({"uptake": 0.5})
    assert p["uptake"].value == 0.5 and p["uptake"].status == "ASSUMPTION"
    assert PARAMS["uptake"].value == 0.7  # original untouched
    with pytest.raises(KeyError):
        with_overrides({"nope": 1})
