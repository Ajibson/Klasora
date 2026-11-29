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

    extra_sections()
    print("\nParameters (Nigeria): " + "; ".join(f"{p.key}={p.value} ({p.status})" for p in PARAMS.values()))


def extra_sections() -> None:
    """Sections added on 29 Nov: global trends, retention, repair, sustainability levers, learning, Tanzania."""
    from klasora.countries import country_params
    from klasora.global_lens import global_trends_summary
    from klasora.learning import learning_priority_effect, national
    from klasora.model.condition import repair_ledger
    from klasora.model.scores import retention_risk
    from klasora.sustainability import curriculum_rollout, rollout

    t = global_trends_summary()
    print("\n### Global trends (provided datasets, aggregate rows)\n")
    print("| Indicator | Value |\n|---|---|")
    for label, v in [
        (f"Out-of-school children and youth, world, {t['oos_first_year']} → {t['oos_last_year']}",
         f"{t['oos_world_first'] / 1e6:,.0f}M → {t['oos_world_last'] / 1e6:,.0f}M ({t['oos_world_change']:+.1%})"),
        ("Change since 2015", f"{t['oos_change_since_2015']:+.1%}"),
        ("Sub-Saharan Africa's share of the world total",
         f"{t['ssa_share_first']:.0%} → {t['ssa_share_last']:.0%} ({t['ssa_first'] / 1e6:,.0f}M → {t['ssa_last'] / 1e6:,.0f}M)"),
        ("Year Sub-Saharan Africa overtook South Asia", str(t["ssa_overtakes_south_asia"])),
        ("Girls ÷ boys, primary net enrolment, world",
         f"{t['gpi_world_first']:.2f} → {t['gpi_world_last']:.2f} ({t['gpi_world_last_year']})"),
        ("Girls ÷ boys, primary, low-income countries", f"{t['gpi_low_first']:.2f} → {t['gpi_low_last']:.2f}"),
        (f"Learning-adjusted years, high vs low income ({t['lays_year']})",
         f"{t['lays_high']:.1f} vs {t['lays_low']:.1f} (gap {t['lays_high'] - t['lays_low']:.1f} years)"),
        ("Secondary net enrolment, Sub-Saharan Africa vs world",
         f"{t['sec_ner_ssa']:.0f}% ({t['sec_ner_ssa_year']}) vs {t['sec_ner_world']:.0f}% ({t['sec_ner_world_year']})"),
    ]:
        print(f"| {label} | {v} |")

    print("\n### Retention: junior secondary seats (JSS data, ₦300bn, ≤10,000 classrooms, ≤20,000 teachers)\n")
    s = load_units("state")
    risk = retention_risk(s)[0]
    rk = dict(zip(s["unit_name"], risk))
    print("| Priority | JSS places | Average retention risk where places go |\n|---|---|---|")
    for label, ov in (("Balanced", {}), ("Retention target (ρ = 1.5)", {"retention_weight": 1.5})):
        r = run_scenario(ScenarioInput("jss", 300_000, 10_000, 20_000, overrides=ov))
        a = r.allocation
        w = (a["places"] * a["unit_name"].map(rk)).sum() / max(a["places"].sum(), 1)
        print(f"| {label} | {n(r.metrics['places_created'])} | {w:.2f} |")

    print("\n### Repair before build (Nigeria, public primary; repair cost is an assumption)\n")
    led = repair_ledger("state")
    rep = run_scenario(ScenarioInput("state", 600_000, 13_000, 194_876, commit_classrooms=True,
                                     repair_budget_ngn_million=100_000)).metrics
    print("| Indicator | Value |\n|---|---|")
    for label, v in [
        ("Classrooms in bad condition (UBEC 2022 T3.2)", f"{n(led['classrooms_bad'])} of {n(led['classrooms_total'])} "
                                                         f"({led['bad_share']:.0%})"),
        ("Pupils in those classrooms (even spread)", n(led["learners_in_bad"])),
        ("Replace all at ₦8.3m vs repair all at ₦3.0m", f"₦{led['replace_cost'] / 1e3:,.0f}bn vs ₦{led['repair_cost'] / 1e3:,.0f}bn"),
        ("Replacement cost avoided by repairing all", f"₦{led['replacement_cost_avoided'] / 1e3:,.0f}bn"),
        ("Scenario: ₦100bn repair budget + Hope-Edu staffed (₦600bn total): classrooms repaired",
         n(rep["classrooms_repaired"])),
        ("… pupils moved into safe classrooms", n(rep["learners_made_safe"])),
        ("… replacement cost avoided", f"₦{rep['replacement_cost_avoided'] / 1e3:,.1f}bn"),
        ("… places for out-of-school children (unchanged: repairs add no seats)", n(rep["places_created"])),
    ]:
        print(f"| {label} | {v} |")

    print("\n### Sustainability: curriculum (SDG 12.8) and reusable textbooks (SDG 12.5), top 10 states\n")
    _, tm = rollout()
    _, cm = curriculum_rollout()
    tg, cg = tm["targeted"], cm["targeted"]
    print("| Lever | Value |\n|---|---|")
    for label, v in [
        ("Curriculum ₦0.5bn: classes equipped / teachers trained", f"{n(cg['classes_equipped'])} / {n(cg['teachers_trained'])}"),
        ("Curriculum: learners per year / learner-years (4 years)", f"{n(cg['learners_per_year'])} / {n(cg['learner_years'])}"),
        ("Curriculum: cost per learner-year", f"₦{cg['cost_per_learner_year_ngn']:,.0f}"),
        ("Textbooks ₦1.5bn: learners reached (first cycle)", n(tg["learners_reached"])),
        ("Textbooks not reprinted (3 cycles)", n(tg["textbooks_not_printed"])),
        ("Cost and paper avoided", f"₦{tg['cost_avoided_ngn'] / 1e9:,.2f}bn; {tg['paper_avoided_tonnes']:,.0f} t"),
        ("Targeting gain vs spreading evenly (score-weighted reach)", f"{tm['targeting_gain']:+.0%}"),
    ]:
        print(f"| {label} | {v} |")

    print("\n### Learning quality (MICS 2021, ages 7-14; national = population-weighted state rates)\n")
    rd, nm = national("reading"), national("numeracy")
    pr = rd["pairs"]
    eff = learning_priority_effect()
    print("| Indicator | Value |\n|---|---|")
    for label, v in [
        ("Children who can read / with basic numeracy", f"{rd['total']:.0f}% / {nm['total']:.0f}%"),
        ("Girls vs boys, reading (37 states)", f"{pr['female_vs_male']['female']:.0f}% vs {pr['female_vs_male']['male']:.0f}%"),
        (f"Rural vs urban, reading ({pr['urban_vs_rural']['states']} states)",
         f"{pr['urban_vs_rural']['rural']:.0f}% vs {pr['urban_vs_rural']['urban']:.0f}%"),
        (f"Poorest vs richest fifth, reading ({pr['richest_vs_poorest']['states']} states)",
         f"{pr['richest_vs_poorest']['poorest']:.0f}% vs {pr['richest_vs_poorest']['richest']:.0f}%"),
        ("Lowest / highest state", f"{rd['lowest'][0]} {rd['lowest'][1]:.0f}% / {rd['highest'][0]} {rd['highest'][1]:.0f}%"),
        ("'Learning poverty first' vs Balanced: share of new classrooms to the 10 lowest-reading states",
         f"{eff['balanced']['classrooms_share']:.0%} → {eff['learning']['classrooms_share']:.0%}"),
        ("… places in those states", f"{n(eff['balanced']['places_in_low'])} → {n(eff['learning']['places_in_low'])}"),
    ]:
        print(f"| {label} | {v} |")

    print("\n### Second country: Tanzania Mainland (BEST 2022 + DHS 2022; TSh costs are assumptions)\n")
    tp = country_params("tz_region")
    tzs = national_summary(compute_gaps(load_units("tz_region"), tp))
    tz = run_scenario(ScenarioInput("tz_region", 500_000, 5_000, 30_000))
    cmp = baseline_comparison(tz).set_index("strategy")
    print("| Indicator | Value |\n|---|---|")
    for label, v in [
        ("Government primary learners / teachers / classrooms",
         f"{n(tzs['learners'])} / {n(tzs['teachers'])} / {n(tzs['classrooms'])}"),
        ("Learners per teacher / per classroom (standards 45 / 45)", f"{tzs['ltr']:.1f} / {tzs['lcr']:.1f}"),
        ("Out-of-school, primary age 7-13 (DHS attendance × population)", n(tzs["oos"])),
        ("Net teacher shortage at 1:45", n(tzs["learners"] / 45 - tzs["teachers"])),
        ("Scenario TSh 500bn (≤5,000 classrooms, ≤30,000 teachers): new teachers / classrooms",
         f"{n(tz.metrics['new_teachers'])} / {n(tz.metrics['new_classrooms'])}"),
        ("… places / learners brought to 1:45", f"{n(tz.metrics['places_created'])} / {n(tz.metrics['learners_to_target'])}"),
        ("… learners per teacher", f"{tz.metrics['ltr_before']:.1f} → {tz.metrics['ltr_after']:.1f}"),
        ("… learners to 1:45, proportional / biggest-need-first (same resources)",
         f"{n(cmp.loc['Proportional to population', 'learners_to_target'])} / "
         f"{n(cmp.loc['Greedy: biggest need first', 'learners_to_target'])}"),
    ]:
        print(f"| {label} | {v} |")


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    main()
