import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.ui import (STATIC, assumption_chip, card, grid, icon, kpi, modelled_chip, naira_m, num,  # noqa: E402,F401
                           page_header, vintage_chip)

from klasora.config import PARAMS  # noqa: E402
from klasora.impact.metrics import METRIC_DEFINITIONS  # noqa: E402
from klasora.optimiser.scenarios import ScenarioInput, baseline_comparison, run_scenario  # noqa: E402

STATUS = {"SOURCED": "🟢 Sourced", "TO_VERIFY": "🟡 Citation pending", "ASSUMPTION": "🟠 Assumption",
          "PLACEHOLDER": "🔴 Placeholder"}

page_header("Impact & Method", [vintage_chip("2022"), assumption_chip(), modelled_chip("LGA layer modelled")],
            "What Klasora's allocations achieve, how the numbers are produced, and what is real, modelled or assumed.")

# Same scenarios as docs/IMPACT_ASSESSMENT.md (scripts/impact_summary.py)
A = run_scenario(ScenarioInput("state", 107_900, 13_000, 0, commit_classrooms=True))
B = run_scenario(ScenarioInput("state", 500_000, 13_000, 194_876, commit_classrooms=True))
C = run_scenario(ScenarioInput("lga", 120_000, 13_000, 0, commit_classrooms=True, redeploy=True))
cmpA = baseline_comparison(A).set_index("strategy")["places_created"]
floor, greedy = cmpA["No new resources (existing spare capacity only)"], cmpA["Greedy: biggest need first"]
gain = A.metrics["places_created"] - floor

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
st.caption("Scenarios under stated assumptions, not predictions. Full tables: docs/IMPACT_ASSESSMENT.md.")

st.markdown("#### How Klasora works")
tabs = st.tabs(["01 · Data", "02 · Model", "03 · Optimiser", "04 · Validation"])
with tabs[0]:
    st.markdown("""
Harmonises **UBEC's 2022 Digest** (public primary enrolment, teachers, classrooms, schools and the 6–11 population, all
37 states, transcribed page by page) with **MICS 2021** primary out-of-school rates. Out-of-school counts are
rate × population (8.78M; MICS publishes 8.98M). A **modelled LGA layer** downscales state totals to 774 LGAs using
GRID3 school locations and HDX population data.""")
with tabs[1]:
    st.markdown("""
For every state or LGA: teachers needed to bring current learners to the **1:35 policy norm**, teachers and classrooms
**above** what current learners need (idle capacity), and gaps if every out-of-school child enrolled. At national level
this reproduces **UBEC's published shortage of 194,876 exactly**.""")
with tabs[2]:
    st.markdown("""
A mixed-integer linear programme (HiGHS via SciPy) chooses **new teachers, new classrooms and within-state teacher
redeployment** to maximise places for out-of-school children plus (weighted) learners brought to 35:1, within the
budget and policy caps. **Every place needs both a classroom seat and a teacher.** The AI assistant can only call this
optimiser; it cannot invent figures.""")
with tabs[3]:
    st.markdown("""
- Every constraint is checked in tests and in notebook 04; solves take 0.03–0.6 s.
- Klasora is compared with **proportional** and **biggest-need-first** allocation given the same resources.
- Notebook 05 varies every assumption: Klasora's weighted-impact advantage stays positive in all 18 runs.
- Recorded AI answers are re-checked: any number not produced by a tool is flagged.""")

left, right = st.columns([1.6, 1], gap="large")
with left:
    st.markdown("#### Data sources, vintage & licence")
    st.dataframe(pd.DataFrame([
        ("UBEC Digest of Basic Education Statistics (public schools)", "2022", "Government publication", "Real"),
        ("UBEC National Personnel Audit (shortage 194,876)", "2022/23", "Government publication", "Real"),
        ("MICS 2021 primary out-of-school rates (UNICEF fact sheets)", "2021", "© UNICEF, cited", "Real"),
        ("HDX COD-AB boundaries · COD-PS population (projections)", "2020 / 2022", "CC BY-IGO", "Real"),
        ("GRID3 Nigeria schools (locations)", "see data/SOURCES.md", "CC BY", "Real"),
        ("geoBoundaries state boundaries", "2022", "CC BY 4.0", "Real"),
        ("LGA learners, teachers, classrooms, out-of-school", "2022 (downscaled)", "MIT · this project", "Modelled"),
        ("Unit costs (classroom, teacher, redeployment)", "–", "Team assumption", "Assumption"),
    ], columns=["Dataset", "Vintage", "Licence", "Status"]), hide_index=True, width="stretch",
        column_config={"Dataset": st.column_config.TextColumn(width="large"),
                       "Vintage": st.column_config.TextColumn(width="small")})
    st.markdown("#### Parameters")
    st.dataframe(pd.DataFrame([{"Parameter": p.label, "Value": p.value, "Unit": p.unit, "Status": STATUS[p.status],
                                "Range tested": f"{p.low}–{p.high}" if p.low is not None else "", "Note": p.note}
                               for p in PARAMS.values()]), hide_index=True, width="stretch")
with right:
    card(f"""<div class="k-eyebrow">{icon('fact_check')} Transparency & known limits</div>
<p style="margin:10px 0 6px 0"><b>Real vs. modelled.</b> State figures are published (UBEC 2022, MICS 2021). LGA
figures are modelled from state totals and are illustrative. Unit costs are assumptions: no official classroom cost or
salary scale was obtainable.</p>
<p style="margin:0 0 6px 0"><b>Model limits.</b></p>
<ul style="margin:0;padding-left:18px;color:var(--k-muted)">
<li>Uses 2022 baselines; later recruitment is not reflected.</li>
<li>Does not model insecurity, seasonal access or travel time.</li>
<li>Enrolment uptake is a single assumed share (0.5–0.9 tested).</li>
<li>Several states report enrolment above their 6–11 population; flagged, not altered.</li>
</ul>""")
    with st.expander("Metric definitions"):
        st.dataframe(pd.DataFrame([{"Metric": k, "Definition": v} for k, v in METRIC_DEFINITIONS.items()]),
                     hide_index=True, width="stretch")
