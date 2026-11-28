### Baseline situation (public primary, UBEC 2022; OOS from MICS 2021 rates)

| Indicator | Value |
|---|---|
| Enrolled learners | 24,292,746 |
| Teachers | 499,202 |
| Classrooms | 408,194 |
| Learners per teacher | 48.7 |
| Learners per classroom | 59.5 |
| Primary-age out-of-school children | 8,778,483 |
| Teacher shortage at 1:35, sum of state deficits | 251,587 |
| Teachers above the 1:35 norm, sum of state surpluses | 56,711 |
| Classrooms above the 35-per-room norm, sum of state surpluses | 28,765 |

### Scenario results

| Metric | A: Hope-Edu 13,000 classrooms, no new teachers (state) | B: 13,000 classrooms + up to 194,876 new teachers, ₦500bn (state) | C: A + within-state teacher redeployment (LGA, modelled) |
|---|---|---|---|
| New classrooms | 13,000 | 13,000 | 13,000 |
| New teachers | 0 | 87,133 | 0 |
| Teachers redeployed within states | 0 | 0 | 8,407 |
| **Places for out-of-school children** | 957,098 | 1,021,758 | 953,045 |
| Expected extra enrolment (uptake 0.5 / 0.7 / 0.9) | 478,549 / 669,969 / 861,388 | 510,879 / 715,231 / 919,582 | 476,522 / 667,132 / 857,740 |
| Existing learners brought to 1:35 | 0 | 2,984,948 | 164,627 |
| Learners per teacher, before → after | 48.7 → 50.6 | 48.7 → 43.2 | 48.7 → 50.6 |
| Total cost (₦ bn) | 107.9 | 500.0 | 110.0 |
| Cost per place (₦ m) | 0.113 | 0.489 | 0.115 |
| Cost per expected extra child enrolled (₦ m) | 0.161 | 0.699 | 0.165 |
| Idle classroom seats used | 502,125 | 566,805 | 498,695 |
| **Resource waste avoided (₦ bn)** | 119.1 | 134.4 | 154.0 |
| Places above the no-new-resources floor | 454,974 | 519,634 | 492,474 |
| **Cost per place above the floor (₦ m)** | 0.237 | 0.962 | 0.223 |

### Klasora vs naive allocation (same new teachers and classrooms)

**Scenario A**

| Strategy | Places | Learners to 1:35 |
|---|---|---|
| Klasora (optimised) | 957,098 | 0 |
| No new resources (existing spare capacity only) | 502,124 | 0 |
| Proportional to population | 600,389 | 0 |
| Greedy: biggest need first | 502,124 | 0 |

**Scenario B**

| Strategy | Places | Learners to 1:35 |
|---|---|---|
| Klasora (optimised) | 1,021,758 | 2,984,948 |
| No new resources (existing spare capacity only) | 502,124 | 0 |
| Proportional to population | 958,210 | 1,426,784 |
| Greedy: biggest need first | 957,124 | 2,202,198 |

**Scenario C**

| Strategy | Places | Learners to 1:35 |
|---|---|---|
| Klasora (optimised) | 953,045 | 164,627 |
| No new resources (existing spare capacity only) | 460,571 | 0 |
| Proportional to population | 535,427 | 0 |
| Greedy: biggest need first | 460,571 | 0 |

Parameters: target_ltr=35 (SOURCED); target_lcr=35 (SOURCED); uptake=0.7 (ASSUMPTION); horizon_years=3 (ASSUMPTION); cost_classroom=8.3 (ASSUMPTION); cost_teacher_year=1.5 (ASSUMPTION); cost_redeploy=0.25 (ASSUMPTION); max_redeploy_share=0.3 (ASSUMPTION); equity_weight=0.0 (ASSUMPTION); quality_weight=0.5 (ASSUMPTION)
