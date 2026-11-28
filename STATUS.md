# Klasora: Status

Deadline: Sun 29 Nov 2026, 22:00 WAT · Feature freeze Sun 15:00 · Code freeze Sun 18:00 · Submit by Sun 20:00

## Milestones
| Milestone | State | Notes |
|-----------|-------|-------|
| M0 Scaffold | ✅ done (Sat 10:45) | Repo skeleton, data contract (`klasora/schema.py`), params (`klasora/config.py`), fixture data, app stub, tests |
| M1 Data (state level) | ✅ done (Sat 11:30) | `data/SOURCES.md`; UBEC 2022 Digest + MICS 2021 rates transcribed; `state_master.csv` (37 states) sums exactly to printed national totals |
| M2a Optimiser (fixtures) | ✅ done (Sat 10:50) | MILP (scipy HiGHS), baselines, metrics, scenario runner |
| M2b Optimiser on real state data | ✅ done (Sat 11:35) | National gap at 1:35 = **194,876 = UBEC exactly** (tested). Solves in ~0.05s. |
| M3 App v1 | ✅ done (Sat 10:58), now on real data | Overview, Map & Gaps, Scenario Builder, Ask Klasora, Methodology |
| M3 Deploy to Streamlit Cloud | ⏳ **needs a person** | share.streamlit.io → repo Ajibson/Klasora, main file `app/streamlit_app.py`, Python 3.12, add secrets |
| M4a Agent tools + loop + replay | ✅ done (Sat 10:55) | 6 tools, manual tool-use loop, numcheck, offline replay |
| M4b Demo cache recording | ✅ done (Sat 12:25) | 6 sessions (5 state, 1 LGA) recorded with claude-sonnet-5-5; all replay fresh with zero ungrounded numbers (tested) |
| LGA layer (gate Sat 15:00) | ✅ GO (Sat 12:05) | 774 LGAs modelled from state totals (data/synthetic/), totals preserved exactly; redeploy solves in 0.6s with 5,917 within-state pairs |
| M5a Compare page | ✅ done (Sat 12:35) | 2–3 scenarios side by side with deltas vs option A |
| Notebooks 01–05 | ✅ done (Sat 12:45) | Executed with outputs; weighted-impact advantage positive in all 18 sensitivity runs |
| Impact assessment | ✅ done (Sat 13:00) | docs/IMPACT_ASSESSMENT.md + generated docs/impact_tables.md |
| UI redesign (Stitch design system) | ✅ done (Sat 14:10), live on Cloud | Command Centre, Scenario Planner (save-to-compare), State drill-down, Ask Klasora, Impact & Method; dark + paper themes; 45 view tests on Py 3.12 and 3.14 |
| Track coverage: retention, gender, learning, sustainability, global | ✅ done (Sat 15:27) | Transition & Retention and Sustainability Learning pages; JSS data level; learning weight; notebooks 00 and 06; 8 recorded demo questions; 65 tests (Py 3.12 + 3.14) |
| Project documentation + full README | ⏳ next | |
| M6 Hardening + docs | ⏳ | |
| M7 Deck + video | ⏳ | |

## Key findings so far (all traceable; see data/processed/state_master_checks.json)
- Public primary 2022: 24,292,746 pupils, 499,202 teachers, 408,194 classrooms (UBEC Digest) → 48.7 pupils/teacher, 59.5 pupils/classroom.
- Out-of-school (primary age): 8.78M derived (MICS 2021 rate × 2022 pop) vs 8.98M published by UNICEF/MICS.
- Teacher gap at the 1:35 norm: national net 194,876 (= UBEC). Sum of state deficits 251,587; **18 states hold 56,711 surplus teachers.**
- Hope-Edu 13,000 classrooms, no new teachers (base costs): existing spare capacity alone absorbs 502,124 children; Klasora placement adds 455,000 (every new seat filled); greedy "biggest need first" adds 0; proportional adds 98,265.

## Evidence corrections for the deck (from data/SOURCES.md §4)
- 31.8M / 592,077 / 53.8:1 / 60.1 are **all public levels** (DNEMIS ASC 2024, 53.7% reporting), not primary. Use UBEC 2022 primary figures instead.
- 10.2M OOS = primary age, **2018 data**. MICS 2021: 8.98M (26%). Pick one and label it; Klasora uses MICS 2021.
- 45% NW / 28% NE: **unverified**. Use UNICEF's "66% of OOS children are in the North-East and North-West".
- Hope-Edu: 13,000 classrooms ✔; 500,000 = teachers who *benefit*; 1.5M = children *completing non-formal education*.

## Blocked / needs a person
- **`.env.example` contains a live passcode (uncommitted change).** Move it to `.env` and blank it in `.env.example`.
- Team member names for the title slide (by Sun 15:00).
- Optional: anyone with a real classroom unit cost or teacher salary scale (see manual-fetch list).

## Links
- Repo: https://github.com/Ajibson/Klasora (public)
- App: https://klasora-n7fgddtnoc6ncfpxfaat7k.streamlit.app/ (public)

## Manual data fetches (optional improvements, see data/SOURCES.md §6)
1. MICS 2021 Survey Findings Report (state OOS rates to 1 decimal)
2. NPE 2013 official PDF (NERDC)
3. UBEC classroom unit cost (2023 Appropriation Act)
4. SUBEB/CONPSS teacher salary scale

## Parameters
- No PLACEHOLDER parameters remain. Costs are labelled ASSUMPTIONS with low/base/high ranges.

## v3 (official brief) — implemented Sat 16:24
| Item | State |
|---|---|
| Global Lens on the 4 provided datasets (benchmarks, clustering, quality tags, notebook 07) | ✅ |
| Retention as headline + scenario target (Retention and Gender page, JSS retention preset, agent states filter) | ✅ |
| Gender parity in stress score and all rankings | ✅ |
| Sustainability Targeting promoted to core (score, rollout, waste avoided, targeted vs even) | ✅ |
| Navigation per Stitch v2 (8 items, Impact / Data and Method split, Select state → drill-down) | ✅ |
| README with assumptions + data-gap tables; SOURCES for provided data | ✅ |
| 9 recorded demo questions (incl. global, retention, sustainability) | ✅ |
| Tests | 75 pass on Python 3.12 and 3.14 |

### Remaining
- Update docs/IMPACT_ASSESSMENT.md and write docs/PROJECT_DOCUMENTATION.md for v3
- Refresh the app guide artifact
- Deck figures; demo video
- Re-record demo cache at 15:00 feature freeze (Sun)

## Track objective coverage (10Alytics Education track)
| Objective | Where in Klasora |
|---|---|
| Minimise educational resource waste | Optimiser, idle capacity, redeployment, waste avoided, reusable kits (books avoided) |
| Optimise primary-to-secondary retention | Transition & Retention page; JSS data level in the planner |
| Pinpoint where sustainability curricula and reusable materials have highest impact | Sustainability Learning page |
| Access, learning quality, out-of-school, gender parity | Command Centre layers, drill-down, retention gender table, learning-poverty weight |
| Global trends | Impact & Method → Global context; notebook 00 |

## Before feature freeze (Sun 15:00)
- Re-record demo cache once more (prompt now says "assumptions", not "placeholders").
