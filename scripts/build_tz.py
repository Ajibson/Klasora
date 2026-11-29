"""Build the Tanzania Mainland region table (data/processed/tz_region_master.csv) and its map
(data/processed/geo/tz_regions.geojson), in the same klasora.schema contract as Nigeria's state table.

Inputs (data/SOURCES.md §11):
  data/raw/manual/tz_best2022_region_primary_gov.csv   BEST 2022 (PO-RALG): government primary schools, enrolment by
                                                       sex, teachers, classrooms (scripts/extract_tz_best.py; every
                                                       column equals the printed Grand Total)
  data/raw/tz_dhs_2022/dhs_api_nar_primary_region_2022.json   DHS 2022 net primary attendance rate by region and sex
                                                       (DHS Program API); also gives the DHS zone of each region
  data/raw/tz_hdx_cod_ps/tza_admpop_adm1_2020_v2.csv   HDX COD-PS 2020 population by region, 5-year age bands
  data/raw/geoboundaries_tza/geoBoundaries-TZA-ADM1_simplified.geojson   region boundaries (CC BY 4.0)

Derived (documented):
  primary_age_pop  BEST 2022 national population aged 7-13 (10,522,172; T2.9) shared across regions by each region's
                   COD-PS share of ages 7-13, estimated as 0.6 × (5-9) + 0.8 × (10-14)   [modelled split]
  oos              (1 − DHS 2022 net attendance rate) × primary_age_pop       [household-survey rate × population,
                   as Nigeria uses MICS]. Note: BEST's administrative NER (94.4%) implies far fewer; surveys count
                   children actually attending.
  access_score     government primary schools per 1,000 children aged 7-13, min-max scaled (proxy)
  pry_gpi          girls ÷ boys enrolled, government primary (T2.5)
  stress_score     mean percentile of learners/teacher, learners/classroom, out-of-school rate and gender gap
                   (|1 − girls/boys|): Nigeria's stress definition without the JSS term, which BEST-by-region lacks here

Run:  python scripts/build_tz.py   (needs shapely for the map rewind)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from klasora.schema import validate_units  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "tz_region_master.csv"
GEO_OUT = ROOT / "data" / "processed" / "geo" / "tz_regions.geojson"
CHECKS = ROOT / "data" / "processed" / "tz_region_master_checks.json"
POP_7_13_2022 = 10_522_172  # BEST 2022 T2.9, population aged 7-13, 2022
ZONE_CODE = {"Western": "WES", "Northern": "NTH", "Central": "CEN", "Southern Highlands": "SHL", "Lake": "LAK",
             "Eastern": "EAS", "Southern": "STH", "South West Highlands": "SWH"}
POP_NAME = {"COAST": "Pwani"}
GEO_NAME = {"Dar-es-salaam": "Dar es Salaam"}


def slug(name: str) -> str:
    return "TZ-" + name.upper().replace(" ", "")[:10]


def dhs() -> pd.DataFrame:
    d = json.loads((RAW / "tz_dhs_2022" / "dhs_api_nar_primary_region_2022.json").read_text())["Data"]
    rows, zone = {}, None
    for x in sorted(d, key=lambda r: r["CharacteristicOrder"]):
        label = x["CharacteristicLabel"]
        if not label.startswith(".."):
            zone = label
            continue
        name = label.lstrip(".").replace(" (since 2016)", "")
        r = rows.setdefault(name, {"region": name, "dhs_zone": zone})
        r[{"ED_NARP_B_BTH": "nar", "ED_NARP_M_MAL": "nar_m", "ED_NARP_W_FEM": "nar_f"}[x["IndicatorId"]]] = x["Value"]
    t = pd.DataFrame(rows.values())
    return t[t["dhs_zone"] != "Zanzibar"]


def population() -> pd.Series:
    p = pd.read_csv(RAW / "tz_hdx_cod_ps" / "tza_admpop_adm1_2020_v2.csv", encoding="utf-8-sig")
    p["region"] = p["ADM1_EN"].map(lambda s: POP_NAME.get(s, s.title().replace("Es Salaam", "es Salaam")))
    p["age_7_13"] = 0.6 * p["T_05_09"] + 0.8 * p["T_10_14"]
    return p.set_index("region")["age_7_13"]


def main() -> None:
    b = pd.read_csv(RAW / "manual" / "tz_best2022_region_primary_gov.csv")
    h = dhs()
    pop = population()
    missing = (set(b["region"]) - set(h["region"])) | (set(b["region"]) - set(pop.index))
    assert not missing, f"Unmatched regions: {missing}"
    d = b.merge(h, on="region", validate="1:1")
    share = d["region"].map(pop) / d["region"].map(pop).sum()
    d["primary_age_pop"] = (share * POP_7_13_2022).round()
    d["oos"] = ((1 - d["nar"] / 100) * d["primary_age_pop"]).round()
    per_1k = d["schools_gov"] / (d["primary_age_pop"] / 1000)
    d["access_score"] = ((per_1k - per_1k.min()) / (per_1k.max() - per_1k.min())).round(3)
    d["pry_gpi"] = d["enrol_f"] / d["enrol_m"]
    out = pd.DataFrame({
        "unit_id": d["region"].map(slug), "unit_name": d["region"], "level": "state",
        "state_code": d["region"].map(slug).str[3:], "state_name": d["region"], "zone": d["dhs_zone"].map(ZONE_CODE),
        "learners": d["enrol"], "learners_source": "TZ_BEST_2022:T2.5 (government schools)", "learners_vintage": "2022",
        "teachers": d["teachers"], "teachers_source": "TZ_BEST_2022:T2.30", "teachers_vintage": "2022",
        "classrooms": d["classrooms"], "classrooms_source": "TZ_BEST_2022:T2.36", "classrooms_vintage": "2022",
        "oos": d["oos"], "oos_source": "derived:TZ_DHS_2022 net primary attendance (region) x primary_age_pop",
        "oos_vintage": "rate 2022; population 2022",
        "primary_age_pop": d["primary_age_pop"],
        "primary_age_pop_source": "derived:TZ_BEST_2022:T2.9 national 7-13 x HDX_COD_PS_TZA 2020 regional share",
        "primary_age_pop_vintage": "2022",
        "access_score": d["access_score"],
        "access_score_source": "derived:TZ_BEST_2022:T2.1 government schools per 1k children 7-13 (proxy)",
        "access_score_vintage": "2022", "is_modelled": False,
        "schools_gov": d["schools_gov"], "pry_enrol_male": d["enrol_m"], "pry_enrol_female": d["enrol_f"],
        "pry_gpi": d["pry_gpi"].round(4), "nar_total_pct": d["nar"], "nar_male_pct": d["nar_m"],
        "nar_female_pct": d["nar_f"], "oos_rate_pct_dhs": (100 - d["nar"]).round(1), "data_quality_flag": "",
    })
    ltr, lcr = out["learners"] / out["teachers"], out["learners"] / out["classrooms"]
    oos_rate, gap = out["oos"] / out["primary_age_pop"], (1 - out["pry_gpi"]).abs()
    out["gender_gap"] = gap.round(4)
    out["stress_score"] = pd.concat([ltr.rank(pct=True), lcr.rank(pct=True), oos_rate.rank(pct=True),
                                     gap.rank(pct=True)], axis=1).mean(axis=1).round(4)
    out = validate_units(out).sort_values("unit_name").reset_index(drop=True)
    OUT.write_text(out.to_csv(index=False))

    # Map: mainland regions only, keyed by unit_id, rings rewound clockwise for Plotly
    from shapely.geometry import mapping, shape
    from shapely.geometry.polygon import orient
    gj = json.loads((RAW / "geoboundaries_tza" / "geoBoundaries-TZA-ADM1_simplified.geojson").read_text())
    ids = dict(zip(out["unit_name"], out["unit_id"]))
    feats = []
    for f in gj["features"]:
        name = GEO_NAME.get(f["properties"]["shapeName"], f["properties"]["shapeName"])
        if name not in ids:
            continue
        g = shape(f["geometry"]).simplify(0.01, preserve_topology=True)
        g = orient(g, sign=-1.0) if g.geom_type == "Polygon" else type(g)([orient(p, sign=-1.0) for p in g.geoms])
        feats.append({"type": "Feature", "properties": {"unit_id": ids[name], "name": name}, "geometry": mapping(g)})
    assert len(feats) == 26, f"{len(feats)} mainland regions in the boundary file"
    GEO_OUT.write_text(json.dumps({"type": "FeatureCollection", "features": feats}))

    checks = {"regions": len(out), "learners": int(out["learners"].sum()), "teachers": int(out["teachers"].sum()),
              "classrooms": int(out["classrooms"].sum()), "primary_age_pop": int(out["primary_age_pop"].sum()),
              "oos_total_derived": int(out["oos"].sum()),
              "national_learners_per_teacher": round(out["learners"].sum() / out["teachers"].sum(), 2),
              "national_learners_per_classroom": round(out["learners"].sum() / out["classrooms"].sum(), 2),
              "teacher_shortage_net_at_45": int(round(out["learners"].sum() / 45 - out["teachers"].sum())),
              "best_admin_ner_2022_pct": 94.4, "note": "OOS uses DHS attendance; BEST's admin NER implies fewer."}
    CHECKS.write_text(json.dumps(checks, indent=2))
    print(json.dumps(checks, indent=2))


if __name__ == "__main__":
    main()
