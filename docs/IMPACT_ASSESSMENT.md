# Klasora: Impact Assessment

*Team Future Imagined · 10Analytics Global Hackathon 2026 · SDG 12 · Education track*

This document defines how Klasora's impact is measured, reports the impact it projects in three policy scenarios,
and sets out how impact would be tracked in a real deployment. **All projected figures are scenarios under stated
assumptions, not predictions.** Every number below is produced by `python scripts/impact_summary.py` (full output in
[`impact_tables.md`](impact_tables.md)) from the data documented in [`data/SOURCES.md`](../data/SOURCES.md).

---

## 1. The problem in numbers (baseline)

Public primary education in Nigeria, 2022 (UBEC Digest of Basic Education Statistics), with out-of-school children
derived from MICS 2021 state rates:

| Indicator | Value |
|---|---|
| Enrolled learners | 24,292,746 |
| Teachers | 499,202 |
| Learners per teacher (policy norm: 35) | 48.7 |
| Learners per classroom (UBE standard: 35) | 59.5 |
| Primary-age children out of school | 8,778,483 |
| National teacher shortage at 1:35 (matches UBEC's published 194,876 exactly) | 194,876 |
| …of which: sum of state-level deficits | 251,587 |
| …offset on paper by teachers above the norm in 18 states | 56,711 |
| Classrooms above the 35-per-room norm (sum of state surpluses) | 28,765 |

**The resource-use problem (SDG 12):** a national shortage figure hides idle capacity. Some states have more teachers
and classrooms than their enrolled learners need, while five states have more than 75 learners per teacher (Katsina
92.5, Kano 78.4; UBEC 2022; Imo and Oyo report over 110 but are flagged for enrolment above their 6–11 population).
Spending that
ignores this builds rooms where no teacher can staff them, and leaves usable capacity idle.

---

## 2. Impact metrics

| # | Metric | Definition / formula | Unit | Why it matters |
|---|---|---|---|---|
| M1 | **Places for out-of-school children** | Σ places filled by currently out-of-school children; each place needs a classroom seat **and** a teacher at the 1:35 norm | children | Access: the core output |
| M2 | Expected extra enrolment | M1 × uptake (0.5 / 0.7 / 0.9) | children | A place is not an enrolment; poverty, distance and insecurity also keep children out |
| M3 | Learners brought to the 1:35 norm | 35 × teachers assigned to existing overcrowded classes | children | Quality: overcrowding relief for children already in school |
| M4 | Learner-teacher ratio, before → after | Σ learners / Σ teachers, nationally and per unit | ratio | Headline quality indicator, comparable with UBEC/DNEMIS |
| M5 | Idle capacity put to use | Idle classroom seats used; teachers redeployed within states | seats; teachers | SDG 12: use what exists before buying new |
| M6 | **Resource waste avoided** | redeployed teachers × (horizon × annual teacher cost − redeployment cost) + (idle seats used ÷ 35) × classroom cost | ₦ | Spending that does not have to happen because existing capacity is used |
| M7 | Cost per place; cost per expected extra child | Total cost ÷ M1; total cost ÷ M2 | ₦ | Value for money |
| M8 | **Cost per place above the floor** | Total cost ÷ (M1 − places existing spare capacity could absorb with no spending) | ₦ | The strict, non-flattered value-for-money measure |
| M9 | **Advantage over naive allocation** | M1 (and M3) for Klasora minus the same for proportional and "biggest need first" allocation **given the same new teachers and classrooms** | children | Isolates the value of *where* resources go |

Formulas are implemented once in [`klasora/impact/metrics.py`](../klasora/impact/metrics.py) and shared by the app,
the AI agent and the notebooks.

---

## 3. Projected impact in three scenarios

Base assumptions: classroom ₦8.3m, teacher ₦1.5m per year over 3 years, redeployment ₦0.25m, uptake 0.7. All costs
are **labelled assumptions**; no official unit cost could be obtained (see §6).

| Metric | **A.** Hope-Edu 13,000 classrooms, no new teachers | **B.** 13,000 classrooms + teachers, ₦500bn | **C.** A + within-state redeployment *(LGA, modelled)* |
|---|---|---|---|
| New classrooms / new teachers | 13,000 / 0 | 13,000 / 87,133 | 13,000 / 0 |
| Teachers redeployed within states | 0 | 0 | 8,407 |
| **M1 Places for out-of-school children** | **957,098** | **1,021,758** | **953,045** |
| M2 Expected extra enrolment (low / base / high) | 478,549 / 669,969 / 861,388 | 510,879 / 715,231 / 919,582 | 476,522 / 667,132 / 857,740 |
| M3 Learners brought to 1:35 | 0 | 2,984,948 | 164,627 |
| M4 Learners per teacher | 48.7 → 50.6 | 48.7 → 43.2 | 48.7 → 50.6 |
| Total cost | ₦107.9bn | ₦500.0bn | ₦110.0bn |
| M8 Cost per place above the floor | ₦0.237m | ₦0.962m* | ₦0.223m |
| M6 Resource waste avoided | ₦119.1bn | ₦134.4bn | ₦154.0bn |

\* Scenario B's cost also buys overcrowding relief for 2.98M existing learners, so cost per place overstates its cost
for access alone.

### What drives these results

**1. Where classrooms go matters more than how many (M9).** With the same 13,000 classrooms and no new teachers:

| Strategy | Places for out-of-school children |
|---|---|
| Existing spare capacity only (no spending) | 502,124 |
| Greedy: build where need looks biggest | 502,124 (+0) |
| Proportional to population | 600,389 (+98,265) |
| **Klasora** | **957,098 (+454,974)** |

Building where out-of-school numbers are largest adds **nothing**: those states have no teachers to staff new rooms.
Klasora places classrooms where teachers already have capacity, so every one of the 455,000 new seats is filled.

**2. Redeployment is low-cost capacity.** Moving 8,407 surplus teachers to under-staffed LGAs in the same state
(scenario C vs A, modelled data) adds about 38,000 places and brings 164,627 learners to the 1:35 norm for ₦2.1bn
extra.

**3. With teachers in the budget, quality gains dominate.** In scenario B Klasora brings 2.98M existing learners to
the norm, against 2.20M (greedy) and 1.43M (proportional) for the same teachers and classrooms.

### Reading "waste avoided" honestly

In scenarios A–C most of the "waste avoided" comes from **existing idle classroom seats** that the model can fill.
That capacity would be available to any strategy that looked for it. Klasora's contribution is to **find it and
plan around it**, not to create it. We report it because it is the SDG 12 point: before building, use what exists.
It is not presented as savings attributable to the optimiser itself.

---

## 4. Robustness

[`notebooks/05_sensitivity.ipynb`](../notebooks/05_sensitivity.ipynb) varies each assumption across its low/base/high
range (classroom cost ₦3.4–15m, teacher cost ₦0.84–2.5m/yr, uptake 0.5–0.9, horizon 1–5 years, norm 30–40, policy
weight 0–1):

- **Klasora's advantage over the best naive strategy, measured on the quantity it optimises (places + weighted
  overcrowding relief), is positive in every one of the 18 runs** (minimum +324,405).
- On places alone Klasora can fall slightly behind (up to −64,711) when the policy weight strongly favours
  overcrowding relief. It deliberately trades a few places for much larger relief. This is a policy choice exposed in
  the app as the *access ↔ quality* slider.
- **Classroom unit cost is the assumption that moves results most.** An official UBEC unit cost is the single
  most valuable data improvement.

---

## 5. Scalability

| Dimension | How Klasora scales |
|---|---|
| Geography | Runs on any table of units with learners, teachers, classrooms, out-of-school counts and population. State (37) and LGA (774) levels run today, solving in 0.03–0.6s. Ward or school level is a data question, not a model change |
| Other countries | Inputs are standard EMIS fields. Countries with an annual school census can plug in directly, and household surveys such as MICS provide out-of-school rates where census data is missing |
| Other resources | The same formulation extends to textbooks, furniture, rehabilitation of the ~195,000 classrooms UBEC reports in bad condition, and climate-education materials |
| Users | Officials use the scenario builder or ask in plain English. The agent can only call the deterministic optimiser, so answers stay auditable as usage grows |
| Cost | Open-source Python and a free-tier deployment. The AI layer is optional, and the tool runs fully offline |

---

## 6. Measuring impact in a real deployment

The figures above are *projections*. A pilot with a State Universal Basic Education Board (SUBEB) would measure
actual impact as follows.

| KPI | Data source | Frequency | Target signal |
|---|---|---|---|
| Enrolment in targeted LGAs vs comparison LGAs | Annual School Census (DNEMIS) | Annual | Difference-in-differences ≥ projected M2 (low) |
| Learners per teacher in receiving vs sending LGAs | DNEMIS / UBEC Personnel Audit | Annual | Receiving LGAs move toward 35 without sending LGAs exceeding it |
| Utilisation of new classrooms (pupils per new room) | SUBEB project monitoring | Termly | ≥ 35 pupils per new room within one year |
| Redeployed teachers still in post after 12 months | SUBEB HR records | Annual | Retention ≥ 80% |
| Actual cost per new place | SUBEB / UBEC expenditure returns | Annual | Within the modelled low–high range |
| Idle capacity remaining (classrooms and teachers above norm) | DNEMIS | Annual | Falling |

**Data improvements that would most raise confidence:** official classroom unit costs and teacher salary scales;
school-level teacher and enrolment counts (so the LGA layer is measured rather than modelled); MICS state rates to one
decimal place.

---

## 7. Limitations

- **LGA figures are modelled** by downscaling published state totals (see `data/synthetic/README.md`); LGA results,
  including redeployment, are illustrative.
- Out-of-school counts combine a 2021 survey rate with a 2022 population projection; the national total is within
  2.2% of the published MICS figure.
- Unit costs and uptake are assumptions with stated ranges.
- The model is single-period and linear. It does not represent travel time, insecurity or individual-school constraints.
- Several states report public primary enrolment above their 6–11 population (over-age pupils); these are flagged,
  not altered.
