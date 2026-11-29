"""Learning quality (MICS 2021 foundational skills, ages 7-14): transcription checks and honest comparisons."""

import pandas as pd

from klasora.config import ROOT
from klasora.learning import associations, learning_priority_effect, learning_table, national

MANUAL = ROOT / "data" / "raw" / "manual"


def test_equity_table_complete_and_in_range():
    eq = pd.read_csv(MANUAL / "mics2021_state_learning_equity.csv")
    assert len(eq) == 37 and eq["state"].is_unique
    vals = eq.filter(like="_pct")
    assert ((vals.dropna(how="all") >= 0) & (vals.dropna(how="all") <= 100) | vals.isna()).all().all()
    # spot checks against the printed table (p.23)
    row = eq.set_index("state")
    assert row.loc["Jigawa", "reading_rural_pct"] == 1 and row.loc["Lagos", "reading_urban_pct"] == 88
    assert row.loc["Akwa Ibom", "reading_richest_pct"] == 90 and pd.isna(row.loc["Benue", "reading_urban_pct"])


def test_group_rates_bracket_the_total_where_reported():
    s = learning_table()
    for k in ("reading", "numeracy"):
        both = s.dropna(subset=[f"{k}_urban_pct", f"{k}_rural_pct"])
        lo = both[[f"{k}_urban_pct", f"{k}_rural_pct"]].min(axis=1)
        hi = both[[f"{k}_urban_pct", f"{k}_rural_pct"]].max(axis=1)
        # the total must lie between urban and rural (allow 1 point: the source rounds down)
        assert ((both[f"{k}_total_pct"] >= lo - 1) & (both[f"{k}_total_pct"] <= hi + 1)).all()


def test_paired_gaps_use_only_states_reporting_both():
    r = national("reading")
    assert r["pairs"]["female_vs_male"]["states"] == 37
    assert r["pairs"]["richest_vs_poorest"]["states"] < 37
    assert r["pairs"]["urban_vs_rural"]["urban"] > r["pairs"]["urban_vs_rural"]["rural"]
    assert r["pairs"]["richest_vs_poorest"]["richest"] > r["pairs"]["richest_vs_poorest"]["poorest"]
    assert r["lowest"][0] == "Jigawa" and r["highest"][0] == "Lagos"


def test_learning_falls_where_out_of_school_rises():
    a = associations("reading").set_index("indicator")["rho"]
    assert a["oos_rate"] < -0.5


def test_learning_priority_moves_classrooms_toward_low_reading_states():
    e = learning_priority_effect()
    assert e["learning"]["classrooms_share"] >= e["balanced"]["classrooms_share"]
    assert e["learning"]["places_in_low"] >= e["balanced"]["places_in_low"]
