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
JSS_OUT = ROOT / "data" / "processed" / "jss_master.csv"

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


def add_extended(out: pd.DataFrame) -> pd.DataFrame:
    """Join the extra published tables (retention, gender, learning, flood risk, materials) and derive measures.

    All inputs are in data/raw/manual and documented in data/SOURCES.md:
      ubec_digest_2022_extended.csv      (scripts/extract_ubec_tables.py; every column equals the printed national row)
      mics2021_state_foundational_learning.csv, mics2021_state_completion_rates.csv, mics2021_state_jss_oos_rate.csv
      climate_flood_by_state.csv         (NIHSA 2026 Annual Flood Outlook, aggregated by state)
      mics2021_state_learning_equity.csv (MICS 2021 reading/numeracy by urban/rural and poorest/richest; blank cells in
                                          the source stay missing and are never filled)
    """
    ext = pd.read_csv(MANUAL / "ubec_digest_2022_extended.csv").drop(columns=["source_id", "page_or_table", "vintage"])
    fl = pd.read_csv(MANUAL / "mics2021_state_foundational_learning.csv")[
        ["state", "reading_total_pct", "reading_male_pct", "reading_female_pct", "numeracy_total_pct",
         "numeracy_male_pct", "numeracy_female_pct"]]
    comp = pd.read_csv(MANUAL / "mics2021_state_completion_rates.csv")[["state", "primary_completion_pct",
                                                                         "jss_completion_pct"]]
    joos = pd.read_csv(MANUAL / "mics2021_state_jss_oos_rate.csv")[["state", "jss_oos_rate_pct"]]
    flood = pd.read_csv(MANUAL / "climate_flood_by_state.csv")[["state", "high_risk_lgas_n", "high_risk_communities_n"]]
    lga_n = pd.read_csv(ROOT / "data" / "synthetic" / "synthetic_lga_master.csv").groupby("state_name").size()

    e = out.merge(ext.rename(columns={"state": "unit_name"}), on="unit_name", how="left", validate="1:1")
    for t in (fl, comp, joos, flood):
        e = e.merge(t.rename(columns={"state": "unit_name"}), on="unit_name", how="left", validate="1:1")
    missing = e.columns[e.isna().any()].tolist()
    if [c for c in missing if c != "data_quality_flag"]:
        raise SystemExit(f"Missing values after join: {missing}")

    eq = pd.read_csv(MANUAL / "mics2021_state_learning_equity.csv").drop(
        columns=["source_id", "page_or_table", "vintage", "notes"])
    e = e.merge(eq.rename(columns={"state": "unit_name"}), on="unit_name", how="left", validate="1:1")
    e["lgas_n"] = e["unit_name"].map(lga_n)
    # Derived (documented calculations)
    e["pry_gpi"] = e["pry_enrol_female"] / e["pry_enrol_male"]                 # girls per boy enrolled, primary
    e["jss_gpi"] = e["jss_enrol_female"] / e["jss_enrol_male"]
    e["jss1_per_p6_completer"] = e["jss1_enrol_2022"] / e["p6_completed_2021"]  # public system only
    e["completion_drop_pp"] = e["primary_completion_pct"] - e["jss_completion_pct"]
    e["jss_oos"] = (e["jss_oos_rate_pct"] / 100 * e["pop_12_14"]).round()
    e["learning_gap"] = (1 - e["reading_total_pct"] / 100).round(3)             # share WITHOUT foundational reading
    e["flood_high_risk_lga_share"] = (e["high_risk_lgas_n"] / e["lgas_n"]).round(3)
    e["jss_basic_sci_books_per_learner"] = (e["jss_basic_sci_books"] / e["jss_enrol"]).round(3)
    e["jss_social_studies_books_per_learner"] = (e["jss_social_studies_books"] / e["jss_enrol"]).round(3)
    # Composite indices (klasora/model/scores.py): percentile-based, documented components
    from klasora.model.scores import add_derived, retention_risk, stress_score
    d = add_derived(e)
    e["gender_gap"] = d["gender_gap"].round(4)
    e["retention_risk"] = retention_risk(e)[0].round(4)
    e["stress_score"] = stress_score(e).round(4)
    return e


def write_jss_master(state: pd.DataFrame) -> pd.DataFrame:
    """Junior secondary (JSS) unit table in the klasora.schema contract, so the same optimiser can plan JSS seats."""
    j = pd.DataFrame({
        "unit_id": state["unit_id"] + "-JSS", "unit_name": state["unit_name"], "level": "state",
        "state_code": state["state_code"], "state_name": state["state_name"], "zone": state["zone"],
        "learners": state["jss_enrol"], "learners_source": "UBEC_DIGEST_2022:T1.4 (JSS)", "learners_vintage": "2022",
        "teachers": state["jss_teachers"], "teachers_source": "UBEC_DIGEST_2022:T6.16", "teachers_vintage": "2022",
        "classrooms": state["jss_classrooms"], "classrooms_source": "UBEC_DIGEST_2022:T3.3",
        "classrooms_vintage": "2022",
        "oos": state["jss_oos"], "oos_source": "derived:MICS2021 JSS rate(UNICEF_EDU_FACTSHEETS_2023:Fig39)xUBEC T1.3",
        "oos_vintage": "rate 2021; population 2022",
        "primary_age_pop": state["pop_12_14"], "primary_age_pop_source": "UBEC_DIGEST_2022:T1.3 (ages 12-14)",
        "primary_age_pop_vintage": "2022",
        "access_score": state["access_score"], "access_score_source": state["access_score_source"],
        "access_score_vintage": "2022", "is_modelled": False,
        "learning_gap": state["learning_gap"], "jss_completion_pct": state["jss_completion_pct"],
        "retention_risk": state["retention_risk"], "gender_gap": state["gender_gap"],
        "data_quality_flag": "",
    })
    j = validate_units(j)
    j.to_csv(JSS_OUT, index=False)
    return j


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
    out = add_extended(out)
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
        "jss_oos_total_derived": int(out["jss_oos"].sum()),
        "jss_oos_mics_published_national": 3_917_000,
        "jss_enrol_total": int(out["jss_enrol"].sum()),
        "jss_teachers_total": int(out["jss_teachers"].sum()),
        "jss1_2022_per_p6_completer_2021_national": round(out["jss1_enrol_2022"].sum() / out["p6_completed_2021"].sum(), 3),
        "primary_gpi_national": round(out["pry_enrol_female"].sum() / out["pry_enrol_male"].sum(), 3),
        "jss_gpi_national": round(out["jss_enrol_female"].sum() / out["jss_enrol_male"].sum(), 3),
        "states_with_high_flood_risk_lgas": int((out["high_risk_lgas_n"] > 0).sum()),
        "high_risk_lgas_total": int(out["high_risk_lgas_n"].sum()),
    }
    return out, checks


if __name__ == "__main__":
    df, checks = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    write_jss_master(df)
    REPORT.write_text(json.dumps(checks, indent=2))
    print(f"wrote {OUT} ({len(df)} rows)")
    print(json.dumps(checks, indent=2))
