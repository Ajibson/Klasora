"""Build data/processed/state_master.csv from the hand-transcribed source tables.

Inputs (all in data/raw/manual/, every value traceable to a page in data/SOURCES.md):
  ubec_digest_2022_state_public_primary.csv   UBEC 2022 Digest: enrolment, teachers, classrooms, schools, pop 6-11
  mics2021_state_primary_oos_rate.csv         UNICEF Education Fact Sheets 2023 (MICS 2021): primary OOS rate %

Derived (documented calculations, tagged 'derived:' in the *_source columns):
  oos          = MICS 2021 primary OOS rate x UBEC 2022 population aged 6-11
  access_score = public primary schools per 1,000 children aged 6-11, min-max scaled to 0-1 (a proxy)

Run:  python scripts/build_processed.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from klasora.schema import validate_units  # noqa: E402

MANUAL = ROOT / "data" / "raw" / "manual"
GEO = ROOT / "data" / "processed" / "geo" / "states.geojson"
OUT = ROOT / "data" / "processed" / "state_master.csv"
REPORT = ROOT / "data" / "processed" / "state_master_checks.json"

# Geopolitical zones (administrative grouping, not data)
ZONES = {
    "NC": ["Benue", "Kogi", "Kwara", "Nasarawa", "Niger", "Plateau", "FCT"],
    "NE": ["Adamawa", "Bauchi", "Borno", "Gombe", "Taraba", "Yobe"],
    "NW": ["Jigawa", "Kaduna", "Kano", "Katsina", "Kebbi", "Sokoto", "Zamfara"],
    "SE": ["Abia", "Anambra", "Ebonyi", "Enugu", "Imo"],
    "SS": ["Akwa Ibom", "Bayelsa", "Cross River", "Delta", "Edo", "Rivers"],
    "SW": ["Ekiti", "Lagos", "Ogun", "Ondo", "Osun", "Oyo"],
}
ZONE_OF = {s: z for z, states in ZONES.items() for s in states}
GEO_NAME_FIX = {"Abuja Federal Capital Territory": "FCT"}

MICS_NATIONAL_OOS_PRIMARY = 8_978_000  # UNICEF Education Fact Sheets 2023, p.24 (MICS 2021)
UBEC_SHORTAGE = 194_876                # UBEC 2022/23 NPA as quoted (see EV_UBEC_SHORTAGE in SOURCES.md)


def iso_codes() -> dict[str, str]:
    g = json.loads(GEO.read_text())
    return {GEO_NAME_FIX.get(f["properties"]["shapeName"], f["properties"]["shapeName"]): f["properties"]["shapeISO"]
            for f in g["features"]}


def build() -> tuple[pd.DataFrame, dict]:
    ubec = pd.read_csv(MANUAL / "ubec_digest_2022_state_public_primary.csv")
    mics = pd.read_csv(MANUAL / "mics2021_state_primary_oos_rate.csv")
    national_printed = ubec[ubec["state"].str.startswith("NATIONAL")].iloc[0]
    ubec = ubec[~ubec["state"].str.startswith("NATIONAL")].copy()
    mics = mics[~mics["state"].str.startswith("NATIONAL")].copy()

    df = ubec.merge(mics[["state", "primary_oos_rate_pct"]], on="state", how="left", validate="1:1")
    missing = df[df["primary_oos_rate_pct"].isna()]["state"].tolist()
    if missing:
        raise SystemExit(f"No MICS rate for: {missing}")

    iso = iso_codes()
    df["state_code"] = df["state"].map(lambda s: iso[s].split("-")[1])
    df["unit_id"] = df["state"].map(iso)
    df["zone"] = df["state"].map(ZONE_OF)
    assert df["zone"].notna().all() and df["unit_id"].notna().all()

    pop = df["pop_6_11_npc2022"].astype(float)
    schools_per_1k = df["public_primary_schools_total"] / pop * 1_000
    access = (schools_per_1k - schools_per_1k.min()) / (schools_per_1k.max() - schools_per_1k.min())

    out = pd.DataFrame({
        "unit_id": df["unit_id"], "unit_name": df["state"], "level": "state", "state_code": df["state_code"],
        "state_name": df["state"], "zone": df["zone"],
        "learners": df["enrol_public_primary"], "learners_source": "UBEC_DIGEST_2022:T1.4", "learners_vintage": "2022",
        "teachers": df["teachers_public_primary"], "teachers_source": "UBEC_DIGEST_2022:T6.9", "teachers_vintage": "2022",
        "classrooms": df["classrooms_public_primary"], "classrooms_source": "UBEC_DIGEST_2022:T3.2",
        "classrooms_vintage": "2022",
        "oos": (df["primary_oos_rate_pct"] / 100 * pop).round(),
        "oos_source": "derived:MICS2021_rate(UNICEF_EDU_FACTSHEETS_2023:Fig38)xUBEC_DIGEST_2022:T1.2",
        "oos_vintage": "rate 2021; population 2022",
        "primary_age_pop": pop, "primary_age_pop_source": "UBEC_DIGEST_2022:T1.2 (NPC projection, ages 6-11)",
        "primary_age_pop_vintage": "2022",
        "access_score": access.round(3),
        "access_score_source": "derived:UBEC_DIGEST_2022:T2.1 schools per 1k children 6-11 (proxy)",
        "access_score_vintage": "2022",
        "is_modelled": False,
        # extra (non-contract) columns used for context and data-quality flags
        "classrooms_good": df["classrooms_good"], "classrooms_bad": df["classrooms_bad"],
        "teachers_qualified": df["teachers_qualified"], "oos_rate_pct_mics": df["primary_oos_rate_pct"],
        "public_primary_schools": df["public_primary_schools_total"],
    })
    flags = []
    for _, r in out.iterrows():
        f = []
        if r["learners"] > r["primary_age_pop"]:
            f.append("Public primary enrolment exceeds the 6-11 population (over-age pupils or data issue)")
        flags.append("; ".join(f))
    out["data_quality_flag"] = flags
    out = validate_units(out).sort_values("unit_name").reset_index(drop=True)

    tau = 35
    checks = {
        "states": int(len(out)),
        "sum_matches_printed_national": {
            c: bool(out[c].sum() == national_printed[src])
            for c, src in [("learners", "enrol_public_primary"), ("teachers", "teachers_public_primary"),
                           ("classrooms", "classrooms_public_primary"), ("primary_age_pop", "pop_6_11_npc2022")]
        },
        "national_learners_per_teacher": round(out["learners"].sum() / out["teachers"].sum(), 2),
        "national_learners_per_classroom": round(out["learners"].sum() / out["classrooms"].sum(), 2),
        "oos_total_derived": int(out["oos"].sum()),
        "oos_mics_published_national": MICS_NATIONAL_OOS_PRIMARY,
        "oos_ratio_derived_to_published": round(out["oos"].sum() / MICS_NATIONAL_OOS_PRIMARY, 3),
        "teacher_shortage_national_net_at_35": int(round(out["learners"].sum() / tau - out["teachers"].sum())),
        "teacher_shortage_ubec_quoted": UBEC_SHORTAGE,
        "teacher_deficit_sum_of_state_deficits_at_35":
            int(round((out["learners"] / tau - out["teachers"]).clip(lower=0).sum())),
        "teacher_surplus_sum_of_state_surpluses_at_35":
            int(round((out["teachers"] - out["learners"] / tau).clip(lower=0).sum())),
        "states_with_teacher_surplus_at_35": out.loc[out["teachers"] > out["learners"] / tau, "unit_name"].tolist(),
        "data_quality_flags": out.loc[out["data_quality_flag"] != "", "unit_name"].tolist(),
    }
    return out, checks


if __name__ == "__main__":
    df, checks = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    REPORT.write_text(json.dumps(checks, indent=2))
    print(f"wrote {OUT} ({len(df)} rows)")
    print(json.dumps(checks, indent=2))
