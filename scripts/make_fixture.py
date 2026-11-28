"""Write a tiny FICTIONAL dataset matching klasora.schema, for tests and parallel development.

These numbers are invented test inputs, not data about Nigeria. They never appear in the app
outside an explicit "fixture mode" and every source is tagged 'fixture:'.
"""

from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent.parent / "data" / "fixtures" / "units_fixture.csv"

# unit_id, name, state_code, state_name, zone, learners, teachers, classrooms, oos, pop, access
ROWS = [
    ("XA-01", "Fixture LGA A1", "XA", "Fixture State A", "NW", 40_000, 500, 600, 30_000, 90_000, 0.3),
    ("XA-02", "Fixture LGA A2", "XA", "Fixture State A", "NW", 20_000, 800, 700, 2_000, 30_000, 0.8),  # teacher + classroom surplus
    ("XA-03", "Fixture LGA A3", "XA", "Fixture State A", "NW", 30_000, 400, 500, 20_000, 70_000, 0.4),
    ("XB-01", "Fixture LGA B1", "XB", "Fixture State B", "SW", 25_000, 900, 800, 1_000, 30_000, 0.9),  # surplus, other state
    ("XB-02", "Fixture LGA B2", "XB", "Fixture State B", "SW", 35_000, 700, 900, 8_000, 50_000, 0.7),
    ("XB-03", "Fixture LGA B3", "XB", "Fixture State B", "SW", 15_000, 300, 300, 12_000, 35_000, 0.2),
]


def build() -> pd.DataFrame:
    recs = []
    for uid, name, sc, sn, zone, L, T, C, O, P, a in ROWS:
        rec = dict(unit_id=uid, unit_name=name, level="lga", state_code=sc, state_name=sn, zone=zone,
                   learners=L, teachers=T, classrooms=C, oos=O, primary_age_pop=P, access_score=a,
                   is_modelled=False)
        for c in ("learners", "teachers", "classrooms", "oos", "primary_age_pop", "access_score"):
            rec[f"{c}_source"] = "fixture:synthetic_test_data"
            rec[f"{c}_vintage"] = "n/a"
        recs.append(rec)
    return pd.DataFrame(recs)


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    build().to_csv(OUT, index=False)
    print(f"wrote {OUT}")
