"""Global trends are computed only from the provided datasets' aggregate rows; check they are internally consistent."""

import pandas as pd

from klasora.global_lens import (WB_REGIONS, enrolment_by_region, global_trends_summary, gpi_change, lays_by_income, no_formal_world,
                                 oos_by_region)


def test_regions_sum_to_world_every_year():
    o = oos_by_region()
    assert set(o["region"]) == set(WB_REGIONS)
    by_year = o.groupby("year").agg(regions=("value", "sum"), world=("world", "first"))
    assert ((by_year["regions"] / by_year["world"] - 1).abs() < 1e-6).all()


def test_headline_facts():
    t = global_trends_summary()
    assert t["oos_first_year"] == 1990 and t["oos_last_year"] == 2019
    assert -0.35 < t["oos_world_change"] < -0.25            # ~-31% since 1990
    assert abs(t["oos_change_since_2015"]) < 0.05           # stalled since 2015
    assert t["ssa_share_last"] > t["ssa_share_first"]       # concentration in Sub-Saharan Africa
    assert t["ssa_last"] > t["ssa_first"]
    assert t["ssa_overtakes_south_asia"] == 2016
    assert t["gpi_world_last"] > t["gpi_world_first"]
    assert t["lays_high"] - t["lays_low"] > 6


def test_gpi_change_flags_sparse_and_covers_groups():
    g = gpi_change("Primary")
    assert {"Region", "Income", "World"} <= set(g["kind"])
    ssa = g[g["group"] == "Sub-Saharan Africa"].iloc[0]
    assert ssa["last_year"] < 2015 and ssa["quality"] == "sparse"
    assert not gpi_change("Secondary").empty


def test_secondary_enrolment_by_region():
    se = enrolment_by_region("Secondary")
    assert {"Sub-Saharan Africa", "World"} <= set(se["group"])
    t = global_trends_summary()
    assert t["sec_ner_ssa"] < t["sec_ner_world"]


def test_lays_and_no_formal_inputs():
    lb = lays_by_income()
    assert lb["income"].nunique() == 4 and lb["lays"].notna().all()
    nf = no_formal_world()
    assert nf["year"].min() == 1990 and nf["year"].max() == 2020
    assert pd.api.types.is_numeric_dtype(nf["value"])
