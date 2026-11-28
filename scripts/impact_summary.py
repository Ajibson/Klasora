"""Print the impact tables used in docs/IMPACT_ASSESSMENT.md (markdown), so every figure there is reproducible.

Usage:  python scripts/impact_summary.py > docs/impact_tables.md
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from klasora.config import PARAMS  # noqa: E402
from klasora.data import load_units  # noqa: E402
from klasora.model.gaps import compute_gaps, national_summary  # noqa: E402
from klasora.optimiser.scenarios import ScenarioInput, baseline_comparison, run_scenario  # noqa: E402

SCENARIOS = {
    "A": ("Hope-Edu 13,000 classrooms, no new teachers (state)",
          ScenarioInput("state", 107_900, 13_000, 0, commit_classrooms=True)),
    "B": ("13,000 classrooms + up to 194,876 new teachers, ₦500bn (state)",
          ScenarioInput("state", 500_000, 13_000, 194_876, commit_classrooms=True)),
    "C": ("A + within-state teacher redeployment (LGA, modelled)",
          ScenarioInput("lga", 120_000, 13_000, 0, commit_classrooms=True, redeploy=True)),
}


def n(x, d=0):
    return "–" if x is None else f"{x:,.{d}f}"


def main() -> None:
    s = national_summary(compute_gaps(load_units("state"), PARAMS))
    print("### Baseline situation (public primary, UBEC 2022; OOS from MICS 2021 rates)\n")
    print("| Indicator | Value |\n|---|---|")
    for label, v, d in [("Enrolled learners", s["learners"], 0), ("Teachers", s["teachers"], 0),
                        ("Classrooms", s["classrooms"], 0), ("Learners per teacher", s["ltr"], 1),
                        ("Learners per classroom", s["lcr"], 1), ("Primary-age out-of-school children", s["oos"], 0),
                        ("Teacher shortage at 1:35, sum of state deficits", s["overcrowding_teacher_gap"], 0),
                        ("Teachers above the 1:35 norm, sum of state surpluses", s["teacher_surplus"], 0),
                        ("Classrooms above the 35-per-room norm, sum of state surpluses", s["classroom_surplus"], 0)]:
        print(f"| {label} | {n(v, d)} |")

    print("\n### Scenario results\n")
    print("| Metric | " + " | ".join(f"{k}: {v[0]}" for k, v in SCENARIOS.items()) + " |")
    print("|---|" + "---|" * len(SCENARIOS))
    res = {k: run_scenario(v[1]) for k, v in SCENARIOS.items()}
    rows = [
        ("New classrooms", lambda m: n(m["new_classrooms"])),
        ("New teachers", lambda m: n(m["new_teachers"])),
        ("Teachers redeployed within states", lambda m: n(m["teachers_redeployed"])),
        ("**Places for out-of-school children**", lambda m: n(m["places_created"])),
        ("Expected extra enrolment (uptake 0.5 / 0.7 / 0.9)",
         lambda m: " / ".join(n(m["expected_enrolment"][k]) for k in ("low", "base", "high"))),
        ("Existing learners brought to 1:35", lambda m: n(m["learners_to_target"])),
        ("Learners per teacher, before → after", lambda m: f"{m['ltr_before']:.1f} → {m['ltr_after']:.1f}"),
        ("Total cost (₦ bn)", lambda m: n(m["cost_total"] / 1e3, 1)),
        ("Cost per place (₦ m)", lambda m: n(m["cost_per_place"], 3)),
        ("Cost per expected extra child enrolled (₦ m)", lambda m: n(m["cost_per_expected_child"], 3)),
        ("Idle classroom seats used", lambda m: n(m["idle_seats_used"])),
        ("**Resource waste avoided (₦ bn)**", lambda m: n(m["waste_avoided"] / 1e3, 1)),
    ]
    for label, f in rows:
        print(f"| {label} | " + " | ".join(f(r.metrics) for r in res.values()) + " |")
    floors = {k: baseline_comparison(r).set_index("strategy").loc[
        "No new resources (existing spare capacity only)", "places_created"] for k, r in res.items()}
    print("| Places above the no-new-resources floor | " + " | ".join(
        n(r.metrics["places_created"] - floors[k]) for k, r in res.items()) + " |")
    print("| **Cost per place above the floor (₦ m)** | " + " | ".join(
        n(r.metrics["cost_total"] / (r.metrics["places_created"] - floors[k]), 3)
        if r.metrics["places_created"] > floors[k] else "–" for k, r in res.items()) + " |")

    print("\n### Klasora vs naive allocation (same new teachers and classrooms)\n")
    for k, r in res.items():
        cmp = baseline_comparison(r)
        print(f"**Scenario {k}**\n")
        print("| Strategy | Places | Learners to 1:35 |\n|---|---|---|")
        for _, row in cmp.iterrows():
            print(f"| {row['strategy']} | {n(row['places_created'])} | {n(row['learners_to_target'])} |")
        print()

    print("Parameters: " + "; ".join(f"{p.key}={p.value} ({p.status})" for p in PARAMS.values()))


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    main()
