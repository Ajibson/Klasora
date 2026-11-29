# Klasora: Project Documentation

*Team Future Imagined · 10Alytics Global Hackathon 2026 · SDG 12 · Education track*

**Live app:** https://klasora.streamlit.app/ · **Repository:** https://github.com/Ajibson/Klasora ·
**Impact assessment:** [IMPACT_ASSESSMENT.md](IMPACT_ASSESSMENT.md) · **Data sources:** [../data/SOURCES.md](../data/SOURCES.md)

This document explains what Klasora is, how it is built, how each number is produced, and how to run, test, extend
and deploy it. The README is the short version; this is the full reference.

---

## 1. What Klasora is

Klasora is a decision-support tool for education planners. It answers one question in several forms: **where should
the next teacher, classroom, repair or reusable textbook go to reach the most children for the money?**

| Track brief | Klasora's answer |
|---|---|
| Analyse global trends in access, learning quality, out-of-school populations and gender parity | **Global Lens**: trends, a world map and peer benchmarks on the four provided datasets |
| Minimise educational resource waste | **Scenario Planner**: an optimiser that uses idle capacity, redeploys surplus teachers, places classrooms where teachers can staff them and repairs before building |
| Optimise primary-to-secondary retention | **Retention and Gender**: retention-risk index, junior secondary planning, retention priority in the optimiser |
| Pinpoint where sustainability curricula and reusable materials have the highest SDG 12 impact | **Sustainability Targeting**: a 0–100 targeting score, a curriculum rollout (SDG 12.8) and a reusable-textbook rollout (SDG 12.5) |
| Decision support | **Ask Klasora**: a Claude agent that answers in plain English by calling the same tools, with every number checked |

**Who it is for:** planning officers at Nigeria's Universal Basic Education Commission (UBEC), the 37 State Universal
Basic Education Boards (SUBEBs) and the Federal Ministry of Education; the same tool runs for Tanzania's regional
planners (PO-RALG).

**Principles** (enforced in code and tests):
1. Never fabricate data. Gaps are shown, tagged or excluded with a count; nothing is imputed silently.
2. Every figure carries its source, year and a quality tag: *reported*, *derived*, *proxy*, *modelled*, *carried
   forward*, *sparse*, *no data in source*, or *assumption*.
3. Outputs are **scenarios under stated assumptions**, not predictions.
4. The AI never produces numbers itself; it calls deterministic tools, and any figure no tool produced is flagged.

---

## 2. Architecture

```mermaid
flowchart LR
  subgraph Sources
    A1[UBEC 2022 Digest] --- A2[MICS 2021 fact sheets]
    A3[4 provided track datasets] --- A4[World Bank WDI + classification]
    A5[GRID3 / HDX / geoBoundaries] --- A6[NIHSA 2026 flood]
    A7[Tanzania BEST 2022 + DHS 2022]
  end
  subgraph Build["scripts/ (offline, reproducible)"]
    B1[extract_*.py] --> B2[build_processed / build_lga / build_global_lens / build_tz]
  end
  subgraph Data["data/processed (+ data/synthetic)"]
    C1[state_master · jss_master · lga layer · tz_region_master]
    C2[global_lens_* · geo/*.geojson · checks.json]
  end
  subgraph Core["klasora/ (Python package)"]
    D1[schema + countries + config] --> D2[gap model + scores]
    D2 --> D3[optimiser: MILP + baselines + evaluate]
    D3 --> D4[impact metrics]
    D5[global_lens · learning · sustainability · condition · sdg]
  end
  subgraph App["app/ (Streamlit)"]
    E1[10 pages + drill-down]
    E2[Ask Klasora: Claude tool-use loop]
  end
  Sources --> Build --> Data --> Core --> App
  E2 -- calls --> Core
```

- **`klasora/`** holds all analysis. It has no Streamlit dependency, so the app, the AI agent, the notebooks and the
  tests share one implementation of every formula.
- **`app/`** is presentation only: it calls `klasora` and formats results.
- **`scripts/`** rebuild every processed file from raw sources; each writes a `*_checks.json` with reconciliation
  results.

### Repository layout

```
app/
  streamlit_app.py     router: navigation, sidebar (Country, Geography, Select state), stale-module reset
  views/               one file per page (see §6)
  components/          ui.py (design system), maps.py (choropleths), common.py (cached data, current level/country),
                       agent_mode.py (live vs offline AI), tutorial.py (guided tour), motion.py
klasora/
  schema.py            data contract every unit table must pass
  countries.py         country registry: levels, currency, norms, unit costs, zones, wording
  config.py            parameters (value, unit, status SOURCED/ASSUMPTION, range, note) and presets
  data/                dataset registry and cached loader (keyed on file modification time)
  model/               gaps.py (gap model), scores.py (composite indices), condition.py (classroom condition)
  optimiser/           lp.py (MILP), evaluate.py, baselines.py, scenarios.py (single entry point)
  impact/metrics.py    every impact metric and its definition
  global_lens.py       benchmarks, peers, clusters, global trends (provided datasets)
  learning.py          foundational learning by state, sex, location and wealth
  sustainability.py    targeting score, textbook rollout, curriculum rollout
  sdg.py               SDG target wording and feature mapping
  agent/               tools.py (9 tools), loop.py (Claude tool-use loop), numcheck.py, replay.py, prompts.py
data/
  raw/manual/          transcriptions (committed; every row cites page/table and vintage)
  raw/provided/        the 4 track datasets, unchanged (committed)
  raw/<source>/        original downloads (not committed; URLs in SOURCES.md)
  processed/           tables and maps the app reads; *_checks.json
  synthetic/           the MODELLED Nigerian LGA layer
  demo_cache/          recorded AI sessions for offline mode
notebooks/             00–08, executed with outputs
scripts/               extract, build, record and report scripts
tests/                 131 tests
docs/                  this file, impact assessment, generated impact tables
```

---

## 3. Data pipeline

### 3.1 Sources

Full citations, URLs, page or table references, licences and verification status are in
[data/SOURCES.md](../data/SOURCES.md). In brief:

| Source | Used for | Level | How it is processed |
|---|---|---|---|
| UBEC 2022 Digest of Basic Education Statistics | Public primary and JSS enrolment by sex, teachers, classrooms (good/bad), schools, population 6–11 and 12–14, transition, textbooks | 37 states | Extracted from the PDF text layer by `scripts/extract_ubec_tables.py`; every column equals the printed national row |
| MICS 2021 (UNICEF Education Fact Sheets 2023) | Out-of-school rates, completion, foundational reading and numeracy by sex, location and wealth | 37 states | Read from published maps and tables, cross-checked against the report text and zoomed images |
| 4 provided track datasets | Enrolment by sex, out-of-school children, learning-adjusted years, no formal education | ~200 countries | `scripts/build_global_lens.py`: pre-1990 rows excluded, latest year tagged, nothing imputed |
| World Bank classification and WDI | Peer groups; regional context | Countries/regions | API downloads, whitespace-normalised |
| GRID3, HDX COD-AB/PS, geoBoundaries | School points, boundaries, population | LGA / state | Point-in-polygon, simplification, winding fix |
| NIHSA 2026 Annual Flood Outlook | Share of LGAs at high flood risk | 37 states | Community records aggregated; totals reconcile with the official launch figures |
| Tanzania BEST 2022 Regional Data | Government primary schools, enrolment by sex, teachers, classrooms | 26 regions | `scripts/extract_tz_best.py`; every column equals the printed Grand Total |
| Tanzania DHS 2022 (DHS Program API) | Net primary attendance by region and sex; zones | 26 regions | Out-of-school = (1 − attendance) × population |

### 3.2 The data contract

Every unit table (`state_master.csv`, `jss_master.csv`, `synthetic_lga_master.csv`, `tz_region_master.csv`) must pass
`klasora.schema.validate_units`:

- **IDs:** `unit_id`, `unit_name`, `level`, `state_code`, `state_name`, `zone` (validated against the country's zones).
- **Five metrics**, each with `<col>_source` and `<col>_vintage`: `learners`, `teachers`, `classrooms`, `oos`,
  `primary_age_pop`, plus `access_score` (0–1 proxy).
- **`is_modelled`**: true when any value on the row is downscaled rather than published; modelled sources start
  with `modelled:` and derived ones with `derived:`.

The optimiser, app and agent only read tables that pass this contract. Adding a country or a level means producing
one such table.

### 3.3 Derived quantities (documented in the build scripts)

| Quantity | Formula | Tag |
|---|---|---|
| Nigeria out-of-school | MICS 2021 state rate × UBEC 2022 population 6–11 | derived (national total within 2.2% of MICS's published 8.98M) |
| Nigeria JSS out-of-school | MICS JSS rate × UBEC population 12–14 | derived (3.98M vs 3.92M published) |
| LGA learners, teachers, classrooms, out-of-school | State totals shared by GRID3 school counts and child population; state sums preserved exactly | modelled |
| LGA classrooms in bad condition | State bad-condition share applied to modelled LGA classrooms | modelled |
| Tanzania population 7–13 | BEST national total × HDX regional share of 0.6×(5–9) + 0.8×(10–14) | modelled split of a published total |
| Tanzania out-of-school | (1 − DHS net attendance) × population 7–13 | derived (BEST's administrative enrolment implies far fewer; stated in the app) |
| Access score | Public schools per 1,000 school-age children, min–max scaled | proxy |
| Gender gap | Mean of \|1 − girls/boys\| for primary and JSS enrolment | derived |
| Retention proxy | Completion of different cohorts (73% → 68% → 54%) | proxy |

### 3.4 Reconciliation checks

Written by the build scripts and asserted in tests:
- UBEC learners, teachers, classrooms and population sum to the printed national rows; the teacher gap at 1:35 is
  **194,876**, exactly UBEC's published shortage.
- LGA columns sum back to state totals exactly.
- BEST 2022 Tanzania columns sum to the printed Grand Total (10,872,508 pupils; 173,276 teachers; 141,749 classrooms;
  17,181 schools); enrolment agrees across three tables.
- The provided datasets' seven World Bank regions sum exactly to their World row.
- NIHSA high-risk LGAs reconcile with the official 266.

---

## 4. Analytical methods

### 4.1 Gap model (`klasora/model/gaps.py`)

For each unit, with target learners per teacher τ<sub>t</sub> and per classroom τ<sub>c</sub> (Nigeria 35/35 from the
National Policy on Education and UBE standards; Tanzania 45/45 from BEST 2022):

- learners per teacher and per classroom;
- teachers needed for current learners, `max(0, L/τt − T)`; teachers above the norm (idle capacity), `max(0, T − L/τt)`;
- classrooms above the norm, `max(0, C − L/τc)`; gaps if every out-of-school child enrolled;
- an allocation weight `1 + λ(1 − access) + γ·learning gap + ρ·retention risk` (λ, γ, ρ are policy sliders).

### 4.2 Optimiser (`klasora/optimiser/lp.py`)

A mixed-integer linear programme solved with SciPy's HiGHS interface (0.03–0.8 s).

**Decisions per unit i:** new teachers *t<sub>i</sub>*, new classrooms *c<sub>i</sub>*, teachers for overcrowding
*u<sub>i</sub>*, places for out-of-school children *y<sub>i</sub>*, classrooms repaired *k<sub>i</sub>*; and
redeployments *r<sub>p</sub>* for within-state pairs (surplus unit → needing unit, LGA level only).

**Objective:** maximise Σ w<sub>i</sub> y<sub>i</sub> + μ τ<sub>t</sub> Σ u<sub>i</sub> (places weighted by need plus
overcrowding relief weighted by the quality weight μ), with tiny cost tie-breakers.

**Constraints:**
- *Seats:* y<sub>i</sub> ≤ τ<sub>c</sub> (spare classrooms<sub>i</sub> + c<sub>i</sub>): a place needs a classroom seat.
- *Teachers:* u<sub>i</sub> + y<sub>i</sub>/τ<sub>t</sub> ≤ spare teachers<sub>i</sub> + t<sub>i</sub> + inflow − outflow:
  a place needs a teacher; no place adds to an overcrowded class.
- *Redeployment cap:* a unit can send at most a set share (30%) of its surplus.
- *Budget:* classroom, teacher (salary × years) and redeployment costs ≤ budget − repair budget.
- *Repairs (optional):* k<sub>i</sub> ≤ classrooms in bad condition; repair cost ≤ reserved repair budget. Repairs
  never add seats: those rooms are already in use, so they move existing pupils into safe rooms.
- *Policy caps:* total new teachers and classrooms; optionally build exactly N classrooms (a commitment such as
  Hope-Edu's 13,000).

**Evaluation and baselines** (`evaluate.py`, `baselines.py`): every strategy is scored by the same rules. Klasora is
compared with "no new resources", "proportional to population" and "biggest need first", given the same totals of new
teachers and classrooms. On the quantity it optimises (places plus weighted overcrowding relief), Klasora beats the best naive strategy in all 18 sensitivity runs (notebook 05); on places alone it can trade a few for much larger overcrowding relief when the quality weight is high.

**Scenario runner** (`scenarios.py`): `run_scenario(ScenarioInput)` is the single entry point for the app, agent and
notebooks. Each scenario has a stable ID (a hash of its inputs, omitting unset options so old IDs stay valid) and is
cached per data-file version.

### 4.3 Composite scores (`klasora/model/scores.py`)

Each score is the mean of a state's percentile ranks on named inputs; no hidden weights, no machine learning.

| Score | Inputs |
|---|---|
| Stress | learners per teacher, learners per classroom, out-of-school rate, gender gap |
| Retention risk | completion drop primary → JSS, JSS out-of-school rate, gender gap, out-of-school density, learners per teacher |
| Sustainability targeting (0–100) | dropout risk (completion drop, JSS out-of-school, gender gap) · resource pressure (crowding, share without a Basic Science textbook) · learner volume (scaled, not ranked) · optional flood exposure |

### 4.4 Global Lens (`klasora/global_lens.py`)

Benchmarks (peer median, interquartile range, share of peers doing worse) against Sub-Saharan Africa, low income,
lower-middle income or the world; k-means clusters on four standardised indicators (k = 4 by silhouette, 142
countries with complete data, 61 left out rather than imputed); global trends from the aggregate rows; a world
choropleth. **No modelling beyond benchmarking and clustering** on the sparse provided files.

### 4.5 Learning, condition and sustainability

- **Learning** (`learning.py`): population-weighted national rates (labelled as our calculation); gaps compared only
  over states that report both groups; Spearman associations labelled as associations, not causes; the effect of the
  learning-poverty priority measured with the optimiser.
- **Classroom condition** (`model/condition.py`): bad-condition counts, pupils in those rooms, the national
  repair-vs-replace ledger and a same-money comparison.
- **Sustainability** (`sustainability.py`): top-N proportional allocation capped at a coverage ceiling, compared with
  an even split. Textbooks: learners reached, books not reprinted, ₦ and paper avoided. Curriculum: classes equipped
  (kit + one trained teacher), learners per year, learner-years, cost per learner-year.

### 4.6 Countries (`klasora/countries.py`)

Each country declares its data levels, currency, norms, unit costs (with status and range), zone names and wording.
`country_params(level)` returns the parameters the gap model and optimiser use, so Tanzania runs at 45:1 in shillings
while Nigeria runs at 35:1 in naira. A country is selected through its data level, which keeps the app safe for many
concurrent users.

---

## 5. Ask Klasora (AI agent)

| Part | Detail |
|---|---|
| Model | `claude-sonnet-5-5` via the Anthropic Python SDK, manual tool-use loop (`agent/loop.py`), server-side fallback on refusals |
| Tools (`agent/tools.py`) | `get_gap_summary`, `get_unit_profile`, `run_scenario` (with optional repair budget), `compare_scenarios`, `compare_to_baselines`, `plan_sustainability_rollout` (with optional curriculum budget), `retention_risk_ranking`, `global_benchmark`, `explain_assumptions` |
| Grounding | The system prompt forbids stating numbers not returned by a tool. `agent/numcheck.py` extracts every number in the answer and flags any that no tool output contains (tolerating rounding, units such as M/bn/% and sign; small counts ≤ 12 and years are skipped) |
| Transparency | Each answer has a "How I got this" trace: every tool call, its input and a one-line output summary; raw outputs on request |
| Offline mode | `agent/replay.py` replays recorded sessions (`data/demo_cache/`), **re-executing every tool call against current code**; if any output differs from the recording, the answer is flagged stale (and a test fails) |
| Live mode | Needs `ANTHROPIC_API_KEY` and `KLASORA_MODE=auto`; optional passcode; capped at 15 live questions per session |

The agent's tools use Nigeria's data; with Tanzania selected, Ask Klasora says so.

---

## 6. The app

Streamlit 1.67 with `st.navigation`; a custom design system ("Dawn Civic-Tech", `components/ui.py`) with dark and
light themes; responsive down to phone width; a guided tour and per-page help.

| Page | Country | Reads | Shows |
|---|---|---|---|
| Home | Both | All headline figures computed live | Hero, Nigeria/Tanzania pressure map, three-step walkthrough, features, SDG targets |
| Command Centre | Both | Country unit table, provided datasets | National KPIs, peers, 10 map layers (Nigeria), priority insight, 5 most underserved |
| Global Lens | Any of 203 | Provided datasets | Global trends, world map, peer benchmarks, gender and out-of-school trends, clusters |
| Learning Quality | Nigeria | MICS 2021 | Reading and numeracy by state, sex, location, wealth; links to the planner |
| Retention and Gender | Nigeria | MICS 2021, UBEC 2022, JSS table | Proxy funnel, gender gap by zone, retention-risk ranking and map |
| Scenario Planner | Both | Unit table + country parameters | Presets, budget and caps, repair budget (Nigeria), priorities, before/after map, impact, comparison with naive plans, save to compare |
| Sustainability Targeting | Nigeria | MICS, UBEC, NIHSA | Targeting score, "why this place", curriculum and textbook levers, targeted vs even |
| Ask Klasora | Nigeria | Agent tools | Chat with tool trace and number checks; live allocation panel |
| Impact | Nigeria | Fixed scenarios | Results by objective, SDG targets, pilot KPIs |
| Data and Method | Both | SOURCES, parameters | Method, sources and licences, parameter register, data-gap register, metric definitions |
| State drill-down | Nigeria | LGA layer, GRID3 points | LGA map with schools, state figures, recommended actions |

**Robustness on Streamlit Cloud:** data caches are keyed on file modification time; a stale-module reset in the
router reloads `klasora` and `app/components` after a push; the selected country survives page changes.

---

## 7. Running, testing and deploying

```bash
git clone https://github.com/Ajibson/Klasora.git klasora && cd klasora
python3.12 -m venv .venv && source .venv/bin/activate       # Python 3.12–3.14 tested
pip install -r requirements.txt
streamlit run app/streamlit_app.py                           # http://localhost:8501, fully offline

pip install -r requirements-dev.txt
pytest                                                       # 131 tests
python scripts/make_notebooks.py                             # re-execute notebooks 00–08
python scripts/impact_summary.py > docs/impact_tables.md     # regenerate impact tables
```

**Rebuilding data** (needs the raw downloads listed in SOURCES.md, plus geopandas/shapely and poppler's `pdftotext`):
`extract_ubec_tables.py` → `build_processed.py` → `build_lga.py`; `build_global_lens.py`; `extract_tz_best.py` →
`build_tz.py`.

**Live AI mode:** copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY`, `KLASORA_MODE=auto` (optionally
`KLASORA_LIVE_PASSCODE`). Re-record the offline demo with `python scripts/record_demo_cache.py`.

**Deploying (Streamlit Community Cloud):** main file `app/streamlit_app.py`; secrets from
`.streamlit/secrets.toml.example`. After a push that changes many modules, a one-time reboot is the safest refresh.

### What the tests check

| Area | Examples |
|---|---|
| Data integrity | Contract on every table; UBEC and BEST totals equal printed totals; LGA sums preserved; MICS transcription spot checks; regions sum to World |
| Gap model and optimiser | 194,876 reproduced; every constraint (seats, teachers, budget, caps, redeployment, repairs) holds; Klasora ≥ naive baselines; repairs add no places; zero repair budget keeps scenario IDs |
| Scores and analyses | Retention, sustainability, learning and global-trend results within expected ranges; paired comparisons use only states reporting both groups |
| Agent | Tool schemas; numcheck; every recorded answer replays fresh with no ungrounded number |
| App | Every page renders at every level and with Tanzania selected; key interactions (presets, drill-down, save to compare) |

---

## 8. Adding a country

1. Find the five numbers per area: learners, teachers, classrooms (school census or statistical yearbook),
   out-of-school rate (MICS or DHS), school-age population (statistics office or HDX).
2. Write an extract script that checks every column against the source's printed totals, and a build script that
   writes `data/processed/<cc>_<level>_master.csv` in the contract (§3.2) and a boundary GeoJSON keyed by `unit_id`.
3. Add the country to `klasora/countries.py` (levels, currency, norms with their source, unit costs as labelled
   assumptions, zones) and its dataset to `klasora/data/__init__.py` and `app/components/maps.py`.
4. Add tests for the totals and the contract. Command Centre and the Scenario Planner then work for it; pages that
   need further indicators stay hidden behind the "uses Nigeria's data" note until those are sourced.

Tanzania took this path: about 26 rows from one government PDF, verified against its printed totals.

---

## 9. Assumptions

All assumptions are in `klasora/config.py` (Nigeria) and `klasora/countries.py` (Tanzania), each with a status,
range and note; they are listed on the Data and Method page, in the planner's hover text and in the README. The main
ones: classroom cost, teacher salary, years of salary counted, redeployment cost, repair cost, enrolment uptake,
textbook price, weight and reuse cycles, curriculum kit and training cost, class size and kit life. Policy weights
(quality, equity, learning, retention, sustainability components) are choices, not data.

---

## 10. Limitations and future work

**Limitations**
- Nigerian LGA figures are modelled from state totals; LGA results are illustrative.
- Retention uses proxies; the model ranks where seats go but does not predict completion.
- Unit costs are assumptions in both countries.
- Single-period, linear model; no travel time, insecurity or school-level constraints.
- Tanzania's out-of-school estimate rests on survey attendance, which differs sharply from administrative enrolment.
- The agent works on Nigeria's data only.

**Next steps**
- Tanzania at council level (BEST publishes council tables): real district data.
- School-level data from DNEMIS / EMIS, replacing the modelled LGA layer.
- Official unit costs and salary scales; cohort transition data.
- Multi-year planning (phasing builds and hiring over a budget cycle).
- Agent tools for any country in the registry.

---

## 11. Licences and credits

Code: MIT. Data keep their own licences (see [SOURCES.md](../data/SOURCES.md)): World Bank, geoBoundaries and GRID3
data under CC BY 4.0 / CC BY; HDX COD under CC BY-IGO; UBEC, UNICEF/MICS, NIHSA, PO-RALG (BEST) and DHS publications
cited as government or agency sources. The four track datasets were provided by the organisers.

Built by **Team Future Imagined** for the 10Alytics Global Hackathon 2026: Azeez Aremu (Team Lead), Odusanya Uthman, Kojo Gankui.
