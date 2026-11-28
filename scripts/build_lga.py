"""Build the MODELLED LGA layer: data/synthetic/synthetic_lga_master.csv + data/processed/geo/lgas.geojson.

Published teacher, classroom, enrolment and out-of-school figures exist only at STATE level. This script
downscales each state's published totals (data/processed/state_master.csv) to its LGAs with simple,
documented rules. Every LGA value is therefore MODELLED (is_modelled=True, sources prefixed 'modelled:'),
and every LGA column sums back exactly to its state total.

Inputs
  COD-AB  data/raw/hdx_cod_ab_nga/extracted/nga_admin2.geojson     LGA polygons (adm2_pcode)
  COD-PS  data/raw/hdx_cod_ps_nga/nga_admpop_2020.xlsx             LGA population by 5-year age band (2020)
  GRID3   data/raw/grid3_nga_education_facilities/Nigeria_Schools_points.csv   school points

Rules (illustrative planning model, not measurement)
  pop 6-11    = 0.8 x (age 5-9) + 0.4 x (age 10-14)  [uniform-within-band assumption], scaled to the state total
  schools     = count of GRID3 public primary points inside the LGA polygon
  teachers    = state teachers   x LGA share of state public primary schools  ("staff follow schools")
  classrooms  = state classrooms x LGA share of state public primary schools
  learners    = state learners   x (0.5 x school share + 0.5 x child-population share)
  oos         = state OOS x normalised [child-pop share x (1 + max(0, 1 - schools-per-child / state average))]
  access      = public primary schools per 1,000 children 6-11, min-max scaled nationally

Run:  python scripts/build_lga.py   (needs requirements-dev.txt: geopandas)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from klasora.schema import validate_units  # noqa: E402

RAW = ROOT / "data" / "raw"
STATE = ROOT / "data" / "processed" / "state_master.csv"
OUT = ROOT / "data" / "synthetic" / "synthetic_lga_master.csv"
GEO_OUT = ROOT / "data" / "processed" / "geo" / "lgas.geojson"
CHECKS = ROOT / "data" / "synthetic" / "synthetic_lga_checks.json"
SCHOOLS_OUT = ROOT / "data" / "processed" / "geo" / "public_primary_schools.csv"

NAME_FIX = {"Federal Capital Territory": "FCT"}
SIMPLIFY_DEG = 0.01  # ~1 km; keeps the map file small


def _share(x: pd.Series, by: pd.Series) -> pd.Series:
    tot = x.groupby(by).transform("sum")
    return np.where(tot > 0, x / tot.replace(0, np.nan), 0.0)


def _allocate(total_by_state: pd.Series, weights: pd.Series, state: pd.Series) -> pd.Series:
    """Split each state's total across its LGAs by `weights`, rounding while preserving the exact total."""
    out = pd.Series(0.0, index=weights.index)
    for s, idx in state.groupby(state).groups.items():
        w = weights.loc[idx].clip(lower=0).astype(float)
        if w.sum() == 0:
            w = pd.Series(1.0, index=idx)
        raw = total_by_state[s] * w / w.sum()
        flo = np.floor(raw)
        rem = int(round(total_by_state[s] - flo.sum()))
        if rem > 0:
            flo.loc[(raw - flo).sort_values(ascending=False).index[:rem]] += 1
        out.loc[idx] = flo
    return out


def build():
    states = pd.read_csv(STATE).set_index("unit_name")

    lga = gpd.read_file(RAW / "hdx_cod_ab_nga" / "extracted" / "nga_admin2.geojson")[
        ["adm2_pcode", "adm2_name", "adm1_name", "geometry"]]
    lga["state"] = lga["adm1_name"].replace(NAME_FIX)
    missing_states = set(lga["state"]) - set(states.index)
    assert not missing_states, missing_states

    # Population 6-11 (COD-PS 2020)
    pop = pd.read_excel(RAW / "hdx_cod_ps_nga" / "nga_admpop_2020.xlsx", sheet_name="nga_admpop_adm2_2020")
    pop["p611"] = 0.8 * (pop["F_05_09"] + pop["M_05_09"]) + 0.4 * (pop["F_10_14"] + pop["M_10_14"])
    lga = lga.merge(pop[["ADM2_PCODE", "p611"]], left_on="adm2_pcode", right_on="ADM2_PCODE", how="left")
    lga["p611"] = lga["p611"].fillna(0.0)

    # Public primary schools per LGA (GRID3 points in polygon)
    sc = pd.read_csv(RAW / "grid3_nga_education_facilities" / "Nigeria_Schools_points.csv", low_memory=False,
                     usecols=["globalid", "category", "management", "longitude", "latitude"])
    sc = sc[(sc["category"] == "Primary") & (sc["management"] == "Public")].dropna(subset=["longitude", "latitude"])
    pts = gpd.GeoDataFrame(sc, geometry=gpd.points_from_xy(sc["longitude"], sc["latitude"]), crs="EPSG:4326")
    joined = gpd.sjoin(pts, lga[["adm2_pcode", "geometry"]], predicate="within", how="left")
    counts = joined.groupby("adm2_pcode").size()
    lga["schools"] = lga["adm2_pcode"].map(counts).fillna(0).astype(int)
    unmatched_points = int(joined["adm2_pcode"].isna().sum())

    st = lga["state"]
    pop_share = pd.Series(_share(lga["p611"], st), index=lga.index)
    school_share = pd.Series(_share(lga["schools"].astype(float), st), index=lga.index)

    s = lambda col: states[col]  # noqa: E731
    lga["primary_age_pop"] = _allocate(s("primary_age_pop"), lga["p611"], st)
    lga["teachers"] = _allocate(s("teachers"), lga["schools"].astype(float), st)
    lga["classrooms"] = _allocate(s("classrooms"), lga["schools"].astype(float), st)
    lga["learners"] = _allocate(s("learners"), 0.5 * school_share + 0.5 * pop_share, st)

    spc = np.where(lga["primary_age_pop"] > 0, lga["schools"] / lga["primary_age_pop"].replace(0, np.nan), 0.0)
    state_spc = lga.assign(spc=spc).groupby("state")["schools"].transform("sum") / \
        lga.groupby("state")["primary_age_pop"].transform("sum")
    under_served = np.clip(1 - spc / state_spc, 0, None)
    lga["oos"] = _allocate(s("oos"), pop_share * (1 + under_served), st)

    per_1k = pd.Series(np.where(lga["primary_age_pop"] > 0, lga["schools"] / lga["primary_age_pop"] * 1000, 0.0))
    per_1k = per_1k.clip(upper=per_1k.quantile(0.98))  # stop a few tiny LGAs dominating the scale
    lga["access_score"] = ((per_1k - per_1k.min()) / (per_1k.max() - per_1k.min())).round(3).to_numpy()

    out = pd.DataFrame({
        "unit_id": lga["adm2_pcode"], "unit_name": lga["adm2_name"], "level": "lga",
        "state_code": lga["state"].map(states["state_code"]), "state_name": lga["state"],
        "zone": lga["state"].map(states["zone"]),
        "learners": lga["learners"], "learners_source": "modelled:UBEC_DIGEST_2022 state total x (0.5 school share + 0.5 child-pop share)",
        "learners_vintage": "2022 (downscaled)",
        "teachers": lga["teachers"], "teachers_source": "modelled:UBEC_DIGEST_2022 state total x GRID3 school share",
        "teachers_vintage": "2022 (downscaled)",
        "classrooms": lga["classrooms"], "classrooms_source": "modelled:UBEC_DIGEST_2022 state total x GRID3 school share",
        "classrooms_vintage": "2022 (downscaled)",
        "oos": lga["oos"], "oos_source": "modelled:state derived OOS x child-pop share weighted by under-service",
        "oos_vintage": "rate 2021; pop 2020-22 (downscaled)",
        "primary_age_pop": lga["primary_age_pop"],
        "primary_age_pop_source": "modelled:COD-PS 2020 age bands (0.8x5-9 + 0.4x10-14) scaled to UBEC 2022 state total",
        "primary_age_pop_vintage": "2020 shares; 2022 totals",
        "access_score": lga["access_score"], "access_score_source": "modelled:GRID3 public primary schools per 1k children",
        "access_score_vintage": "GRID3 (see SOURCES)",
        "is_modelled": True,
        "public_primary_schools_grid3": lga["schools"],
        # state-level MICS 2021 value applied to every LGA in the state (not an LGA measurement)
        "learning_gap": lga["state"].map(states["learning_gap"]) if "learning_gap" in states else 0.0,
        "retention_risk": lga["state"].map(states["retention_risk"]) if "retention_risk" in states else 0.0,
        "gender_gap": lga["state"].map(states["gender_gap"]) if "gender_gap" in states else 0.0,
    })
    out = validate_units(out).sort_values(["state_name", "unit_name"]).reset_index(drop=True)

    sums = out.groupby("state_name")[["learners", "teachers", "classrooms", "oos", "primary_age_pop"]].sum()
    exact = {c: bool((sums[c] == states.loc[sums.index, c]).all()) for c in sums.columns}
    ltr = out["learners"] / out["teachers"].replace(0, np.nan)
    checks = {
        "lgas": int(len(out)), "lgas_without_population": int((out["primary_age_pop"] == 0).sum()),
        "lgas_without_grid3_schools": int((out["public_primary_schools_grid3"] == 0).sum()),
        "grid3_public_primary_points": int(len(pts)), "points_outside_lga_polygons": unmatched_points,
        "state_totals_preserved_exactly": exact,
        "ltr_quantiles": {q: round(float(ltr.quantile(q)), 1) for q in (0.05, 0.25, 0.5, 0.75, 0.95)},
        "lgas_with_teacher_surplus_at_35": int((out["teachers"] > out["learners"] / 35).sum()),
        "teacher_surplus_sum_at_35": int(round((out["teachers"] - out["learners"] / 35).clip(lower=0).sum())),
    }

    geo = lga[["adm2_pcode", "adm2_name", "state", "geometry"]].copy()
    geo["geometry"] = geo.geometry.simplify(SIMPLIFY_DEG, preserve_topology=True)

    pts_out = joined.dropna(subset=["adm2_pcode"]).merge(lga[["adm2_pcode", "state"]], on="adm2_pcode")
    pts_out = pd.DataFrame({"lon": pts_out["longitude"].round(4), "lat": pts_out["latitude"].round(4),
                            "adm2_pcode": pts_out["adm2_pcode"], "state": pts_out["state"]})
    return out, geo, checks, pts_out


if __name__ == "__main__":
    df, geo, checks, schools = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    schools.to_csv(SCHOOLS_OUT, index=False)  # GRID3 public primary points (CC BY), for the drill-down map
    geo.to_file(GEO_OUT, driver="GeoJSON", COORDINATE_PRECISION=4)
    import rewind_geojson  # d3/Plotly need clockwise exterior rings
    rewind_geojson.main([str(GEO_OUT)])
    CHECKS.write_text(json.dumps(checks, indent=2))
    print(f"wrote {OUT} ({len(df)} rows), {GEO_OUT} ({GEO_OUT.stat().st_size / 1e6:.1f} MB)")
    print(json.dumps(checks, indent=2))
