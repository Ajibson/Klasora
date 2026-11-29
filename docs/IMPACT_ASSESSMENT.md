# Klasora: Impact Assessment

*Team Future Imagined: Azeez Aremu (Team Lead), Odusanya Uthman, Kojo Gankui · 10Alytics Global Hackathon 2026 · SDG 12 · Education track*

This document defines how Klasora's impact is measured, reports the impact it projects against each objective of
the track brief, and sets out how impact would be tracked in a real deployment. **All projected figures are scenarios
under stated assumptions, not predictions.** Every number below is produced by `python scripts/impact_summary.py`
(full output in [`impact_tables.md`](impact_tables.md)) from the data documented in
[`data/SOURCES.md`](../data/SOURCES.md), using the same code as the app.

---

## Summary

| Brief objective | What Klasora does | Headline projected impact |
|---|---|---|
| Analyse global trends | Global Lens on the four provided datasets | Out-of-school children fell 31% since 1990 but only 1.3% since 2015; Sub-Saharan Africa now holds 40% of them |
| **(1) Minimise educational resource waste** | Optimiser places classrooms where teachers can staff them, uses idle capacity, redeploys surplus teachers, repairs before building | Same 13,000 classrooms: **+454,974 places vs none** for "biggest need first"; ₦100bn of repairs makes **33,333** classrooms safe for **3.5M** pupils |
| **(2) Optimise primary-to-secondary retention** | Retention-risk index; junior secondary seats weighted toward high-risk states | Same JSS places, sent where dropout risk is higher: average retention risk **0.53 → 0.63** |
| **(3) Target sustainability curricula and reusable materials (SDG 12)** | Targeting score; curriculum (SDG 12.8) and reusable textbooks (SDG 12.5) in the same states | ₦0.5bn: **1,997 classes** equipped and teachers trained; ₦1.5bn: **2.0M** textbooks not reprinted, 500 t of paper avoided; **+64%** reach vs spreading evenly |
| Learning quality and gender parity | Gender gap in every ranking; learning by sex, location and wealth | 28% of children aged 7–14 can read; poorest 7% vs richest 53% |
| Generalisability | A second country runs on the same code | Tanzania Mainland, 26 regions: 68,335 teachers short of its 1:45 standard |

---

## 1. The problem in numbers (baseline)

Public primary education in Nigeria, 2022 (UBEC Digest of Basic Education Statistics), with out-of-school children
derived from MICS 2021 state rates and foundational learning from MICS 2021:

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
| **Classrooms in bad condition** | **195,183 of 408,194 (48%)** |
| Children aged 7–14 with foundational reading / numeracy | 28% / 26% |

**The resource-use problem (SDG 12):** a national shortage figure hides idle capacity. Some states have more teachers
and classrooms than their enrolled learners need, while others have more than 75 learners per teacher (Katsina 92.5,
Kano 78.4; Imo and Oyo report over 110 but are flagged for enrolment above their 6–11 population). Spending that
ignores this builds rooms where no teacher can staff them, leaves usable capacity idle, and lets half the existing
classrooms decay until they must be rebuilt.

---

## 2. Global context: why targeting

From the four provided datasets (aggregate rows; Global Lens and notebook 07):

| Trend | Value |
|---|---|
| Out-of-school children and youth, world, 1990 → 2019 | 370M → 257M (−31%) |
| Change since 2015 | **−1.3%**: progress has stalled |
| Sub-Saharan Africa's share of the world total | 22% → **40%** (82M → 102M; overtook South Asia in 2016) |
| Girls ÷ boys, primary net enrolment, world / low-income countries | 0.89 → 0.97 / 0.74 → 0.94 |
| Learning-adjusted years, high vs low income (2020) | 10.8 vs 4.3 (**6.5 years** of real learning lost) |
| Secondary net enrolment, Sub-Saharan Africa vs world (2018) | 36% vs 66% |

What remains of the out-of-school problem is concentrated in the places with the fewest resources. Spreading new
resources evenly no longer reaches it; the next gains come from targeting. Klasora is a targeting tool.

---

## 3. Impact metrics

| # | Metric | Definition / formula | Unit | Why it matters |
|---|---|---|---|---|
| M1 | **Places for out-of-school children** | Σ places filled by currently out-of-school children; each place needs a classroom seat **and** a teacher at the norm | children | Access: the core output |
| M2 | Expected extra enrolment | M1 × uptake (0.5 / 0.7 / 0.9) | children | A place is not an enrolment; poverty, distance and insecurity also keep children out |
| M3 | Learners brought to the norm | norm × teachers assigned to existing overcrowded classes | children | Quality: overcrowding relief for children already in school |
| M4 | Learner-teacher ratio, before → after | Σ learners / Σ teachers | ratio | Headline quality indicator, comparable with UBEC/DNEMIS |
| M5 | Idle capacity put to use | Idle classroom seats used; teachers redeployed within states | seats; teachers | SDG 12.5: use what exists before buying new |
| M6 | **Resource waste avoided** | redeployed × (horizon × teacher cost − redeployment cost) + (idle seats used ÷ 35) × classroom cost + M12 | ₦ | Spending that does not have to happen |
| M7 | Cost per place; per expected extra child | (total − repair cost) ÷ M1; ÷ M2 | ₦ | Value for money |
| M8 | **Cost per place above the floor** | (total − repair cost) ÷ (M1 − places existing spare capacity absorbs with no spending) | ₦ | The strict, non-flattered value-for-money measure |
| M9 | **Advantage over naive allocation** | M1 and M3 for Klasora minus proportional and "biggest need first" **given the same new teachers and classrooms** | children | Isolates the value of *where* resources go |
| M10 | Classrooms repaired | classrooms in bad condition repaired from a reserved budget | classrooms | SDG 12.5 prevention: keep buildings in service |
| M11 | Pupils moved into safe classrooms | repaired × pupils per classroom | children | Repairs protect pupils already enrolled; they add no seats |
| M12 | Replacement cost avoided | repaired × (classroom cost − repair cost) | ₦ | A classroom left to decay must eventually be rebuilt |
| M13 | Retention risk where places go | place-weighted mean of the retention-risk index | 0–1 | Whether JSS seats reach states where children drop out |
| M14 | Curriculum classes equipped; teachers trained; learner-years | budget ÷ (kit + training); × learners per kit × years in use | classes; teachers; learner-years | SDG 12.8 (indicator 12.8.1: curricula and teacher education) |
| M15 | Textbooks not reprinted; ₦ and paper avoided | learners × books × (reuse cycles − 1); × price; × kg | books; ₦; t | SDG 12.5 reuse and 12.2 resource efficiency |
| M16 | Targeting gain | score-weighted reach, targeted ÷ even split − 1 | % | Value of *where* sustainability resources go |

Formulas are implemented once ([`klasora/impact/metrics.py`](../klasora/impact/metrics.py),
[`klasora/sustainability.py`](../klasora/sustainability.py), [`klasora/model/condition.py`](../klasora/model/condition.py))
and shared by the app, the AI agent and the notebooks.

---

## 4. Objective 1: minimise educational resource waste

Base assumptions: classroom ₦8.3m, teacher ₦1.5m per year over 3 years, redeployment ₦0.25m, repair ₦3.0m, uptake
0.7. All costs are **labelled assumptions**; no official unit cost could be obtained (see §11).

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
| Greedy: build where need looks biggest | 502,124 (adds none) |
| Proportional to population | 600,389 (+98,265) |
| **Klasora** | **957,098 (+454,974)** |

Building where out-of-school numbers are largest adds **nothing**: those states have no teachers to staff new rooms.
Klasora places classrooms where teachers already have capacity, so every one of the 455,000 new seats is filled.

**2. Redeployment is low-cost capacity.** Moving 8,407 surplus teachers to under-staffed LGAs in the same state
(scenario C vs A, modelled data) adds about 38,000 places and brings 164,627 learners to the 1:35 norm for ₦2.1bn
extra.

**3. With teachers in the budget, quality gains dominate.** In scenario B Klasora brings 2.98M existing learners to
the norm, against 2.20M (greedy) and 1.43M (proportional) for the same teachers and classrooms.

### D. Repair before build

| Indicator | Value |
|---|---|
| Classrooms in bad condition (UBEC 2022 T3.2) | 195,183 of 408,194 (48%), about 11.7M pupils in them |
| Replace all at ₦8.3m vs repair all at ₦3.0m | ₦1,620bn vs ₦586bn: **₦1,034bn replacement cost avoided** |
| Scenario D: ₦100bn reserved for repair + scenario B from the remaining ₦500bn | **33,333 classrooms repaired (M10)** |
| M11 Pupils moved into safe classrooms | **3,546,828** |
| M12 Replacement cost avoided | ₦176.7bn |
| M1 Places for out-of-school children | 1,021,780 (B: 1,021,758; the difference is solver rounding) |

Repairs are sent first where the most pupils sit in each bad classroom, weighted by priority. **Repairs add no new
places**: those rooms are already in use, so a repair makes existing pupils safer and keeps a building in service. We
report safety and avoided rebuilding, never extra places.

### Reading "waste avoided" honestly

Most of the "waste avoided" in scenarios A–C comes from **existing idle classroom seats** that the model can fill.
That capacity would be available to any strategy that looked for it. Klasora's contribution is to **find it and plan
around it**, not to create it. We report it because it is the SDG 12 point: before building, use what exists. It is
not presented as savings attributable to the optimiser itself.

---

## 5. Objective 2: primary-to-secondary retention

Nigeria has no cohort data that follows the same children from primary into secondary school. Klasora therefore uses
a labelled **proxy**: MICS 2021 completion rates of different cohorts (primary 73% → junior secondary 68% → senior
secondary 54%). A retention-risk index then combines completion drop, JSS out-of-school rate, gender gap, primary
out-of-school density and learners per teacher.

| Junior secondary scenario (₦300bn, ≤10,000 classrooms, ≤20,000 teachers) | JSS places | M13 Average retention risk where places go |
|---|---|---|
| Balanced priority | 407,325 | 0.53 |
| **Retention target** (retention weight 1.5) | 407,318 | **0.63** |

**What this shows:** the retention priority creates the same number of junior secondary places but sends them to the
states where children are most likely to be lost after primary. That is the honest claim; the model does not predict
how many more children will complete JSS, because no cohort data exists to estimate it.

---

## 6. Objective 3: sustainability curricula and reusable materials

A 0–100 targeting score ranks states by dropout risk, resource pressure (crowding, textbook scarcity) and learner
volume (flood exposure is an optional fourth weight). Both levers then go to the top 10 states:

| Lever | Value |
|---|---|
| **Curriculum (SDG 12.8)**, ₦0.5bn: classes equipped / teachers trained (M14) | **1,997 / 1,997** |
| Learners taught per year / learner-years over a kit's 4-year life | 79,880 / 319,520 |
| Cost per learner-year | ₦1,562 |
| **Reusable textbooks (SDG 12.5)**, ₦1.5bn: learners reached, first cycle | **333,330** |
| M15 Textbooks not reprinted over 3 cycles | 1,999,980 |
| Cost and paper avoided | ₦3.0bn; 500 t |
| **M16 Targeting gain vs spreading the same budget evenly** | **+64%** |

Kit price (₦200,000 per class), training (₦50,000 per teacher), class size (40), kit life (4 years), textbook price,
weight and reuse cycles are all labelled assumptions on sliders.

---

## 7. Learning quality and gender parity

| Indicator (MICS 2021, ages 7–14) | Value |
|---|---|
| Children who can read / with basic numeracy | 28% / 26% (population-weighted state rates, our calculation) |
| Girls vs boys, reading (37 states) | 29% vs 26% |
| Rural vs urban, reading (33 states reporting both) | 18% vs 38% |
| Poorest vs richest fifth, reading (9 states reporting both) | 7% vs 53% |
| Lowest / highest state | Jigawa 2% / Lagos 87% |

Learning is lowest where most children are out of school (rank correlation −0.74 across states; an association, not a
cause). The **gender gap is part of every ranking** (stress, retention risk, targeting), so girls' disadvantage moves
resources. Choosing the **"learning poverty first"** priority raises the 10 lowest-reading states' share of new
classrooms from 19% to 23% (places there 107,916 → 127,897) for almost the same national total.

---

## 8. A second country: Tanzania Mainland

The same code runs on Tanzania's 26 mainland regions, from the government's **BEST 2022** statistics (enrolment,
teachers, classrooms; every column equals the printed totals) and **DHS 2022** attendance, at Tanzania's own
standards (45 pupils per teacher and per classroom) and in shillings.

| Indicator | Value |
|---|---|
| Government primary learners / teachers / classrooms | 10,872,508 / 173,276 / 141,749 |
| Learners per teacher / per classroom (standards 45 / 45) | 62.7 / 76.7 |
| Out-of-school, primary age 7–13 | 2,139,667 (BEST's administrative enrolment implies far fewer; stated in the app) |
| Net teacher shortage at 1:45 | 68,335 |
| Scenario TSh 500bn: new teachers / learners brought to 1:45 | 25,640 / **1,150,202** |
| Same resources, learners brought to 1:45: proportional / biggest-need-first | 1,092,312 / 776,867 |

This demonstrates that adding a country is a data task, not a rewrite.

---

## 9. SDG targets

| Target | What Klasora does | Measured by |
|---|---|---|
| **12.5** Reduce waste through prevention and reuse | Idle capacity first, repair before build, reusable textbooks | M5, M6, M10–M12, M15 |
| **12.8** Education for sustainable development (indicator 12.8.1: curricula, teacher education) | Targets the curriculum where it reaches the most at-risk learners; trains a teacher per class | M14, M16 |
| **12.2** Efficient use of natural resources | Paper not reprinted; buildings kept in service | M12, M15 |
| **4.1** Completion and learning | Places for out-of-school children; JSS seats where children drop out; learning-poverty priority | M1–M3, M13 |
| **4.5** Gender parity and equity | Gender gap in every ranking; learning by sex, location and wealth | §7 |

---

## 10. Robustness

[`notebooks/05_sensitivity.ipynb`](../notebooks/05_sensitivity.ipynb) varies each assumption across its low/base/high
range (classroom cost ₦3.4–15m, teacher cost ₦0.84–2.5m/yr, uptake 0.5–0.9, horizon 1–5 years, norm 30–40, policy
weight 0–1):

- **Klasora's advantage over the best naive strategy, measured on the quantity it optimises (places + weighted
  overcrowding relief), is positive in every one of the 18 runs** (minimum +324,405).
- On places alone Klasora can fall slightly behind (up to −64,711) when the policy weight strongly favours
  overcrowding relief. It deliberately trades a few places for much larger relief. This is a policy choice exposed in
  the app as the optimiser priority.
- **Classroom unit cost is the assumption that moves results most.** An official UBEC unit cost is the single
  most valuable data improvement.
- Repair, curriculum and textbook figures scale linearly with their assumed unit costs; their ranges are on the
  sliders.

---

## 11. Scalability

| Dimension | How Klasora scales |
|---|---|
| Geography | State (37), LGA (774) and Tanzania region (26) levels run today, solving in 0.03–0.6s. Ward or school level is a data question, not a model change |
| Other countries | **Running in Tanzania.** Inputs are five standard school-census fields per area; household surveys (MICS, DHS) give out-of-school rates. A country is one table, one boundary file and one settings entry |
| Other resources | Teachers, classrooms, redeployment, repairs, curriculum kits and textbooks run today; furniture or WASH facilities follow the same pattern |
| Users | Officials use the planner or ask in plain English. The agent can only call the deterministic tools, and any number no tool produced is flagged |
| Cost | Open-source Python and a free-tier deployment. The AI layer is optional, and the tool runs fully offline |

---

## 12. Measuring impact in a real deployment

The figures above are *projections*. A pilot with a State Universal Basic Education Board (SUBEB) would measure
actual impact as follows.

| KPI | Data source | Frequency | Target signal |
|---|---|---|---|
| Enrolment in targeted LGAs vs comparison LGAs | Annual School Census (DNEMIS) | Annual | Difference-in-differences ≥ projected M2 (low) |
| Learners per teacher in receiving vs sending LGAs | DNEMIS / UBEC Personnel Audit | Annual | Receiving LGAs move toward 35 without sending LGAs exceeding it |
| Utilisation of new classrooms (pupils per new room) | SUBEB project monitoring | Termly | ≥ 35 pupils per new room within one year |
| Redeployed teachers still in post after 12 months | SUBEB HR records | Annual | Retention ≥ 80% |
| Repaired classrooms back in "good" condition; actual repair cost | DNEMIS facilities module; SUBEB works records | Annual | Bad-condition share falling; cost within the modelled range |
| Primary 6 → JSS 1 transition, girls and boys, in targeted states | DNEMIS (P6 completers, JSS 1 intake) | Annual | Transition rising faster than in comparison states |
| Curriculum classes teaching with kits; teachers trained | SUBEB / partner monitoring | Termly | ≥ 90% of equipped classes using kits |
| Textbooks still in use after each cycle | School inventories | Annual | Reuse cycles at or above the assumed 3 |
| Foundational reading, girls and boys | Next MICS / national learning assessment | 3–5 years | Gap to the national average narrowing |
| Actual cost per new place | SUBEB / UBEC expenditure returns | Annual | Within the modelled low–high range |

**Data improvements that would most raise confidence:** official classroom and repair unit costs and teacher salary
scales; school-level teacher and enrolment counts (so the LGA layer is measured rather than modelled); cohort
transition data; MICS state rates to one decimal place.

---

## 13. Limitations

- **LGA figures are modelled** by downscaling published state totals; LGA results, including redeployment and LGA
  repair counts, are illustrative.
- **Retention uses proxies** (completion of different cohorts). The model ranks where seats go; it does not predict
  completion.
- **Unit costs, uptake, kit and textbook figures are assumptions** with stated ranges, for both countries.
- Out-of-school counts combine survey rates with population projections: Nigeria's total is within 2.2% of the
  published MICS figure; Tanzania's survey-based figure is far above its administrative estimate.
- "Pupils made safer" assumes pupils are spread evenly across a state's classrooms.
- The model is single-period and linear. It does not represent travel time, insecurity or individual-school
  constraints.
- Several Nigerian states report public primary enrolment above their 6–11 population (over-age pupils); these are
  flagged, not altered. Kano, which receives the most repairs in scenario D, is one of them.
