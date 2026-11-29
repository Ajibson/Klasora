"""Tanzania Mainland region layer (BEST 2022 + DHS 2022): transcription checks and country-aware model."""

import json

import pandas as pd
import pytest

from klasora.config import PROCESSED_DIR, ROOT
from klasora.countries import country, country_of, country_params
from klasora.data import load_units
from klasora.model.gaps import compute_gaps
from klasora.optimiser.scenarios import ScenarioInput, baseline_comparison, run_scenario


def test_best_transcription_matches_printed_grand_totals():
    b = pd.read_csv(ROOT / "data" / "raw" / "manual" / "tz_best2022_region_primary_gov.csv")
    assert len(b) == 26
    assert b["enrol"].sum() == 10_872_508 and b["teachers"].sum() == 173_276
    assert b["classrooms"].sum() == 141_749 and b["schools_gov"].sum() == 17_181
    assert (b["enrol_m"] + b["enrol_f"] == b["enrol"]).all()


def test_region_table_passes_the_shared_contract():
    u = load_units("tz_region")
    assert len(u) == 26 and u["unit_id"].is_unique
    assert u["primary_age_pop"].sum() == pytest.approx(10_522_172, abs=26)
    assert ((u["oos"] >= 0) & (u["oos"] < u["primary_age_pop"])).all()
    assert set(u["zone"]) <= set(country("TZ")["zones"])


def test_map_has_every_region():
    gj = json.loads((PROCESSED_DIR / "geo" / "tz_regions.geojson").read_text())
    assert {f["properties"]["unit_id"] for f in gj["features"]} == set(load_units("tz_region")["unit_id"])


def test_country_norms_and_costs():
    assert country_of("tz_region") == "TZ" and country_of("state") == "NG"
    p = country_params("tz_region")
    assert p["target_ltr"].value == 45 and p["target_lcr"].value == 45 and p["target_ltr"].status == "SOURCED"
    assert "TZS" in p["cost_classroom"].unit
    assert country_params("state")["target_ltr"].value == 35  # Nigeria unchanged


def test_tanzania_shortage_at_its_own_standard():
    g = compute_gaps(load_units("tz_region"), country_params("tz_region"))
    net = g["learners"].sum() / 45 - g["teachers"].sum()
    assert round(net) == 68_335


def test_optimiser_runs_in_shillings_and_beats_naive():
    r = run_scenario(ScenarioInput("tz_region", 500_000, 5_000, 30_000))
    assert r.params["target_ltr"].value == 45 and r.metrics["cost_total"] <= 500_000 + 1
    cmp = baseline_comparison(r).set_index("strategy")
    k = cmp.loc["Klasora (optimised)"]
    for naive in ("Proportional to population", "Greedy: biggest need first"):
        assert k["places_created"] + k["learners_to_target"] >= (cmp.loc[naive, "places_created"]
                                                                 + cmp.loc[naive, "learners_to_target"])


def test_repairs_refused_without_condition_data():
    with pytest.raises(ValueError):
        run_scenario(ScenarioInput("tz_region", 500_000, 5_000, 30_000, repair_budget_ngn_million=50_000))
