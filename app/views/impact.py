import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.ui import (STATIC, assumption_chip, card, compact, grid, icon, kpi, modelled_chip, naira_m, num,  # noqa: E402,F401
                           page_header, vintage_chip)

from klasora.config import PARAMS  # noqa: E402
from klasora.impact.metrics import METRIC_DEFINITIONS  # noqa: E402
from klasora.model.condition import repair_ledger  # noqa: E402
from klasora.sdg import ALIGNMENT, TARGETS  # noqa: E402
from klasora.optimiser.scenarios import ScenarioInput, baseline_comparison, run_scenario  # noqa: E402
from klasora.sustainability import curriculum_rollout, rollout  # noqa: E402
from klasora.global_lens import benchmark, enrolment_gap_children  # noqa: E402
from klasora.data import load_units  # noqa: E402

STATUS = {"SOURCED": "🟢 Sourced", "TO_VERIFY": "🟡 Citation pending", "ASSUMPTION": "🟠 Assumption",
          "PLACEHOLDER": "🔴 Placeholder"}

page_header("Impact", [vintage_chip("2022"), assumption_chip(), modelled_chip("LGA layer modelled")],
            "What Klasora's recommendations achieve against each objective of the track. Scenarios under stated "
            "assumptions, not predictions.")

# Same scenarios as docs/IMPACT_ASSESSMENT.md (scripts/impact_summary.py)
A = run_scenario(ScenarioInput("state", 107_900, 13_000, 0, commit_classrooms=True))
B = run_scenario(ScenarioInput("state", 500_000, 13_000, 194_876, commit_classrooms=True))
C = run_scenario(ScenarioInput("lga", 120_000, 13_000, 0, commit_classrooms=True, redeploy=True))
cmpA = baseline_comparison(A).set_index("strategy")["places_created"]
floor, greedy = cmpA["No new resources (existing spare capacity only)"], cmpA["Greedy: biggest need first"]
gain = A.metrics["places_created"] - floor

st.markdown("#### 1 · Minimise resource waste: place resources where they can be used")
grid([
    kpi("Places for out-of-school children", num(A.metrics["places_created"]), "school", glow=True,
        note=f"<b>What this means:</b> Hope-Edu's 13,000 classrooms, placed where teachers are available, fill every "
             f"new seat ({num(gain)}) on top of {num(floor)} places existing spare capacity can absorb. Building "
             f"where the need looks biggest adds {num(greedy - floor)}."),
    kpi("National learners per teacher", f"{B.metrics['ltr_before']:.1f} → {B.metrics['ltr_after']:.1f}", "groups",
        note=f"<b>What this means:</b> adding {num(B.metrics['new_teachers'])} teachers within ₦500B brings "
             f"{num(B.metrics['learners_to_target'])} existing learners to the 35:1 norm, while creating "
             f"{num(B.metrics['places_created'])} places."),
    kpi("Teachers redeployed (LGA, modelled)", num(C.metrics["teachers_redeployed"]), "recycling",
        note=f"<b>What this means:</b> moving surplus teachers within states adds "
             f"{num(C.metrics['places_created'] - run_scenario(ScenarioInput('lga', 120_000, 13_000, 0, commit_classrooms=True)).metrics['places_created'])}"
             f" places and brings {num(C.metrics['learners_to_target'])} learners to 35:1 for "
             f"{naira_m(C.metrics['cost_redeploy'])}, with no new hiring."),
], cols=3)
R = run_scenario(ScenarioInput("state", 600_000, 13_000, 194_876, commit_classrooms=True,
                               repair_budget_ngn_million=100_000))
LED = repair_ledger("state")
grid([
    kpi("Classrooms in bad condition", f"{num(LED['classrooms_bad'])}", "construction",
        note=f"<b>What this means:</b> {LED['bad_share']:.0%} of public primary classrooms (UBEC 2022), holding about "
             f"{compact(LED['learners_in_bad'])} pupils. Replacing them all would cost {naira_m(LED['replace_cost'])}; "
             f"repairing them {naira_m(LED['repair_cost'])} (assumed unit costs)."),
    kpi("Repair before build: ₦100B", num(R.metrics["classrooms_repaired"]), "health_and_safety", glow=True,
        note=f"<b>What this means:</b> classrooms repaired where the most pupils sit in each one, moving "
             f"{compact(R.metrics['learners_made_safe'])} pupils into safe rooms and avoiding "
             f"{naira_m(R.metrics['replacement_cost_avoided'])} of future rebuilding. New places are unchanged: "
             f"repairs protect existing seats, they don't add new ones."),
    kpi("Replacement cost avoided, all bad classrooms", naira_m(LED["replacement_cost_avoided"]), "savings",
        note=f"<b>What this means:</b> repairing every classroom in bad condition instead of letting it fail and "
             f"rebuilding saves this much (₦{LED['cost_classroom']:.1f}M build vs ₦{LED['cost_repair']:.1f}M repair, "
             "both assumptions)."),
], cols=3)
st.caption("Scenarios under stated assumptions, not predictions. Full tables: docs/IMPACT_ASSESSMENT.md.")


# ---- 2 · Retention --------------------------------------------------------------------------------
st.markdown("#### 2 · Primary-to-secondary retention")
st_ = load_units("state").set_index("unit_name")["retention_risk"]
J0 = run_scenario(ScenarioInput("jss", 300_000, 10_000, 20_000))
J1 = run_scenario(ScenarioInput("jss", 300_000, 10_000, 20_000, overrides={"retention_weight": 1.5}))


def risk_avg(res):
    a = res.allocation
    return float((a["places"] * a["unit_name"].map(st_)).sum() / max(a["places"].sum(), 1))


grid([
    kpi("Junior secondary places (retention target)", num(J1.metrics["places_created"]), "stairs", glow=True,
        note=f"<b>What this means:</b> with up to 10,000 JSS classrooms and 20,000 teachers within ₦300B, places for "
             f"out-of-school 12–14-year-olds. The retention target shifts them toward high-risk states: average "
             f"retention risk where places go rises from {risk_avg(J0):.2f} to {risk_avg(J1):.2f}."),
    kpi("JSS learners per teacher", f"{J1.metrics['ltr_before']:.1f} → {J1.metrics['ltr_after']:.1f}", "groups",
        small=True, note="Learners per teacher, public JSS. Classrooms, not teachers, are the JSS bottleneck "
                         "(64 learners per classroom)."),
    kpi("Completion: primary → JSS", "73% → 68%", "trending_down", small=True,
        note="National baseline (MICS 2021) that a retention programme would be measured against. Proxy funnel."),
], cols=3)

# ---- 3 · SDG 12: sustainability targeting and reuse ---------------------------------------------
st.markdown("#### 3 · Sustainability curricula and reusable materials (SDG 12.8 · 12.5)")
_, SM = rollout()
tg = SM["targeted"]
_, CM = curriculum_rollout()
cg = CM["targeted"]
grid([
    kpi("Sustainability curriculum: classes equipped", num(cg["classes_equipped"]), "school", glow=True,
        note=f"<b>SDG 12.8:</b> ₦0.5B equips {num(cg['classes_equipped'])} classes with reusable kits and trains "
             f"{num(cg['teachers_trained'])} teachers in the top 10 states, teaching {compact(cg['learners_per_year'])} "
             f"learners a year ({compact(cg['learner_years'])} learner-years) at ₦{cg['cost_per_learner_year_ngn']:,.0f} "
             "per learner-year (assumptions)."),
    kpi("Learners reached with reusable textbooks", num(tg["learners_reached"]), "eco",
        note=f"<b>SDG 12.5:</b> top 10 states by targeting score, ₦1.5B, 3 books per learner at ₦1,500 (assumptions)."),
    kpi("Textbooks not newly printed", num(tg["textbooks_not_printed"]), "menu_book", small=True,
        note=f"≈₦{tg['cost_avoided_ngn'] / 1e9:.1f}B and {tg['paper_avoided_tonnes']:,.0f} t of paper avoided over 3 cycles"),
    kpi("Targeting gain", f"+{SM['targeting_gain']:.0%}", "my_location", small=True,
        note="score-weighted reach vs spreading the same budget evenly across 37 jurisdictions"),
], cols=4)

# ---- 4 · Global position --------------------------------------------------------------------------
st.markdown("#### 4 · Nigeria in the global picture (provided datasets)")
bl, bg = benchmark("Nigeria", "Lower-middle income", "lays"), benchmark("Nigeria", "Sub-Saharan Africa", "pri_gpi")
grid([
    kpi("Learning-adjusted years of schooling", f"{bl['value']:.1f} yrs", "school", small=True,
        note=f"vs {bl['peer_median']:.1f} lower-middle-income median (carried forward from 2018)"),
    kpi("Girls ÷ boys, primary net enrolment", f"{bg['value']:.2f}", "wc", small=True,
        note=f"2010 · below {1 - bg['share_of_peers_doing_worse']:.0%} of Sub-Saharan peers (median {bg['peer_median']:.2f})"),
    kpi("No formal education", "28% → 23%", "trending_down", small=True, note="2015 → 2020 (world 14% → 13%)"),
], cols=3)
eg = enrolment_gap_children(load_units("state")["primary_age_pop"].sum())
grid([
    kpi("Gap to the Sub-Saharan enrolment median", f"≈{eg['children'] / 1e6:.1f}M children", "public", small=True,
        note=f"Primary net enrolment {eg['value']:.0f}% ({eg['year']}) vs {eg['peer_median']:.0f}% median, applied to "
             f"the 2022 primary-age population. Illustrative."),
    kpi("Hope-Edu classrooms close", f"{A.metrics['places_created'] / eg['children']:.0%} of it", "apartment",
        small=True, note=f"{num(A.metrics['places_created'])} places · 13,000 classrooms, no new teachers"),
    kpi("₦500B scenario closes", f"{B.metrics['places_created'] / eg['children']:.0%} of it", "payments", small=True,
        note=f"{num(B.metrics['places_created'])} places · 13,000 classrooms and "
             f"{num(B.metrics['new_teachers'])} teachers"),
], cols=3)
st.caption("Benchmarks from the provided track datasets (gender_edu_gap, learning_adjusted_years, basic_edu_share). "
           "Nigeria's latest primary net enrolment in the provided file is 2010, so the gap is a scale reference, "
           "not a target forecast.")

st.markdown("#### SDG targets Klasora works toward")
st.html('<div class="k-card" style="padding:6px 18px">' + "".join(
    f'<div class="k-step"><span class="n" style="min-width:44px">{t}</span><div><div class="verb">{TARGETS[t][1]}</div>'
    f'<div style="color:var(--k-ink);margin:2px 0 4px 0">{what}</div>'
    f'<div style="color:var(--k-muted);font-size:14px">{where} · <b>Measured by:</b> {measure}</div></div></div>'
    for t, what, where, measure in ALIGNMENT) + "</div>")
st.caption("Target wording: UN global indicator framework (A/RES/71/313). " + " ".join(
    f"{t}: {TARGETS[t][0]}" for t in ("12.5", "12.8")))

st.markdown("#### How impact would be measured in a pilot")
st.dataframe(pd.DataFrame([
    ("Enrolment in targeted vs comparison LGAs", "Annual School Census (DNEMIS)", "Annual"),
    ("Primary 6 → JSS 1 transition, girls and boys", "UBEC Digest / DNEMIS", "Annual"),
    ("Learners per teacher and per classroom, receiving vs sending LGAs", "UBEC Personnel Audit", "Annual"),
    ("Textbooks in use per learner; books reused vs reprinted", "SUBEB stock records", "Termly"),
    ("Foundational reading (girls and boys)", "MICS / national learning assessment", "Survey round"),
], columns=["KPI", "Data source", "Frequency"]), hide_index=True, width="stretch")
st.caption("Full method and tables: docs/IMPACT_ASSESSMENT.md.")
