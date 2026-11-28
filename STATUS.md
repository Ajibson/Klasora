# Klasora: Status

Deadline: Sun 29 Nov 2026, 22:00 WAT · Feature freeze Sun 15:00 · Code freeze Sun 18:00 · Submit by Sun 20:00

## Milestones
| Milestone | State | Notes |
|-----------|-------|-------|
| M0 Scaffold | ✅ done (Sat 10:45) | Repo skeleton, data contract (`klasora/schema.py`), params (`klasora/config.py`), fixture data, app stub, tests |
| M1 Data | 🔄 in progress | Evidence verification + downloads running |
| M2a Gap model + optimiser (fixtures) | ✅ done (Sat 10:50) | MILP (scipy HiGHS), evaluate, proportional + greedy baselines, metrics, scenario runner; 12 tests pass; solves in ~0.02s on fixtures. Added `commit_classrooms` so Hope-Edu's 13,000 are built as a fixed commitment. |
| M2b Optimiser on real state data | ⏳ waiting on M1 | Reconcile with UBEC shortage |
| M3 App v1 | ✅ pages built (Sat 10:58) | Overview, Map & Gaps, Scenario Builder, Ask Klasora, Methodology; headless tests pass. Running on fictional fixture data until M1 lands. |
| M3 Deploy to Streamlit Cloud | ⏳ needs a person | Connect repo at share.streamlit.io, main file `app/streamlit_app.py`, Python 3.12, add secrets |
| M4a Agent tools + loop + replay | ✅ done (Sat 10:55) | 6 tools, manual tool-use loop, numcheck, offline replay; 18 tests pass |
| M4b Agent UI + demo cache recording | ⏳ | Needs real data + API key |
| M5 Impact + compare | ⏳ | |
| M6 Hardening + docs | ⏳ | |
| M7 Deck + video | ⏳ | |

## Blocked / needs a person
- Team member names for the title slide (by Sun 15:00).

## Links
- Repo: https://github.com/Ajibson/Klasora (public)

## Manual data fetches needed
- (none yet)

## Parameters still PLACEHOLDER (must be resolved before submission)
- `target_lcr`, `cost_classroom`, `cost_teacher_year`, `cost_redeploy` (see `klasora/config.py`)
