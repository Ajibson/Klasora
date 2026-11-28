# Klasora: Build Plan (v3, awaiting approval)

*Where every classroom finds its light.*
**Team Future Imagined** · 10Alytics Global Hackathon 2026 · SDG 12 · Education track
Hard deadline: **Sun 29 Nov 2026, 22:00 WAT** (portal auto-locks). Code freeze Sun 18:00. Submit by Sun 20:00.

---

# v3 · Revision against the official Education track brief (Sat 28 Nov, 15:45)

**Brief (track objective):** analyse global trends across basic education **access**, **learning quality**,
**out-of-school populations** and **gender parity**. From that, build data-driven insights, predictive models or
decision-support tools that:
1. minimise educational resource waste;
2. optimise primary-to-secondary retention;
3. pinpoint where targeted sustainability curricula and reusable learning materials drive the highest SDG 12 impact.

**Rules:**
- Use the four provided datasets *visibly*.
- Cite every external source.
- Label synthetic and proxy data.
- No ML on the sparse global files beyond benchmarking and clustering.
- Never impute silently; document every gap.

Everything below v3 (the v2 plan) still applies unless this section changes it. It is the history of the build.

## v3.1 What is already built and stays (state at 15:45)

- **Nigeria allocation engine.** A mixed-integer optimiser allocates new teachers and classrooms and redeploys teachers within states, at state and LGA level. It runs on UBEC 2022 data, and its national gap reproduces UBEC's 194,876 shortage exactly. **This remains the main decision-support contribution** (change 5).
- **Claude agent layer.** Seven tools, offline replay of recorded answers, and a check that every number in an answer came from a tool.
- **Earlier additions now promoted or reshaped by v3:**
  - Junior secondary (JSS) data level.
  - MICS 2021 completion, learning and JSS out-of-school data.
  - NIHSA flood risk.
  - World Bank WDI context.
  - Retention page.
  - Sustainability module.
- **Status:** 65 tests pass on Python 3.12 and 3.14. The app is live.

## v3.2 Brief → component → dataset → metric

**P** = provided dataset (`data/raw/provided/`). **E** = external, cited in `data/SOURCES.md`.

| # | Brief requirement | Component (app page · code) | Dataset(s) | Metric(s) shown |
|---|---|---|---|---|
| A1 | Global trends: **access** | Global Lens · `klasora/global_lens.py` | **P** gender_edu_gap (net enrolment, primary/secondary, by sex, ≥1990); **P** basic_edu_share (no formal education, 2015/2020) | Net enrolment trend, focus vs peer median; share with no formal education 2015→2020 |
| A2 | Global trends: **learning quality** | Global Lens | **P** learning_adjusted_years (2010/17/18/20) | LAYS, focus vs peer group, gap in years; ⚑ Nigeria 2018 = 2020 tagged *carried forward* |
| A3 | Global trends: **out-of-school** | Global Lens | **P** out_of_school_children (male/female, 1970–2019); Nigeria **absent** → Nigeria figure from **E** MICS 2021 / UNICEF, tagged *external, not comparable* | Out-of-school counts and trend for peers; girls' share of out-of-school children |
| A4 | Global trends: **gender parity** | Global Lens + Retention and Gender | **P** gender_edu_gap; **E** UBEC 2022 enrolment by sex (Nigeria states) | Gender parity index (female ÷ male net enrolment) and gap in points; Nigeria state GPI |
| A5 | **Benchmarking + clustering** (no other ML) | Global Lens · notebook 07 | The four **P** files, latest year per country | Peer-group medians (region / income); k-means clusters on standardised features (k chosen by silhouette, 3–5); Nigeria's cluster and nearest peers |
| B1 | **(1) Minimise resource waste** | Scenario Planner, State drill-down, Command Centre (built) | **E** UBEC 2022, MICS 2021 (built) | Idle teachers/classrooms put to use, redeployment, waste avoided (₦), cost per place above floor, Klasora vs naive allocation |
| B2 | **(2) Primary-to-secondary retention**: headline + scenario target | Retention and Gender page; Command Centre headline; Planner **retention target** | **E** MICS 2021 completion (primary 73%, JSS 68%, SSS 54%); MICS JSS out-of-school by state; UBEC P6 completers → JSS1, JSS teachers and classrooms; **P** gender_edu_gap (global secondary) | Retention proxy = JSS completion ÷ primary completion (state + national); completion drop (pp); JSS places for out-of-school 12–14-year-olds; retention-risk index; all tagged **proxy** where they are not a true cohort measure |
| B3 | **Gender parity in stress score and all rankings** | Command Centre stress score, all ranked lists, drill-down, agent tools | **E** UBEC 2022 enrolment by sex (primary, JSS); MICS reading by sex | Gender gap = \|1 − GPI\| added as a stress-score component; GPI column in every ranking |
| B4 | **(3) Sustainability targeting**: promoted to **core** | Sustainability Targeting page · `klasora/sustainability.py` (rebuilt) | **E** MICS completion + JSS out-of-school; UBEC 2022 ratios, textbooks, enrolment; optional **E** NIHSA flood | Targeting score 0–100 = dropout risk + resource pressure + learner volume (sliders); "Why this place?"; targeted vs spread evenly; **waste avoided** (textbooks not newly printed, ₦ avoided, tonnes of paper) |
| C | Decision support on top | Ask Klasora (built) + new tools | All of the above | Tool trace; number grounding check |

## v3.3 New and changed components

### 1. Global Lens (new page + `klasora/global_lens.py` + notebook 07)

- **Ingest** (`scripts/build_global_lens.py`). Load the four provided CSVs and keep the raw files as they are.
  - Restrict gender_edu_gap to **1990 onward**. Pre-1990 rows look modelled and are excluded, with the count documented.
  - Write tidy, latest-value tables to `data/processed/global_*.csv`, with a `quality` column: `reported`, `carried_forward`, `sparse` or `missing`.
  - Tag Nigeria's LAYS 2018 = 2020 as **carried forward**.
  - Mark Nigeria's absence from out_of_school_children as **missing in source**.
  - Note that Nigeria's primary enrolment series ends in 2010 and it has no secondary series.
- **Peer groups.** Sub-Saharan Africa, low income and lower-middle income come from the World Bank country classification (external, cited), unless the provided files already include region/income aggregates. Check on ingest. Plus a custom group of hand-picked countries.
- **Benchmarking.** For each indicator, the focus country's latest value against the peer median and interquartile range. The comparison uses only years where both exist; the year is stated beside each value.
- **Clustering.**
  - k-means on standardised latest-value features: LAYS, share with no formal education, primary and secondary net enrolment, the gender gap at each level, and out-of-school rate where present.
  - Only countries with enough features are included, with no imputation. The count of countries left out is reported.
  - k is chosen by silhouette score and the scores are shown.
  - Output: cluster profiles, Nigeria's cluster, and Nigeria's nearest peers. Nigeria joins only if it has the minimum features, otherwise the page says so.
- **Page** (design `global_lens`):
  - focus country and peer-group selector;
  - LAYS comparison, no formal education 2015→2020;
  - out-of-school trend for peers (Nigeria shown as "No data in source", with the external MICS figure beside it, labelled);
  - gender gap trends, the cluster map/table, data-quality tags, and "What this means for Nigeria".

### 2. Retention and Gender (reshaped from Transition & Retention)

- **Headline retention metric** (Command Centre + this page): **primary → JSS completion 73% → 68%** (MICS 2021) and a **retention proxy** of 0.93 (68 ÷ 73).
- **Funnel**: primary completion 73% → JSS completion 68% → senior secondary completion 54% (MICS 2021, p.8).
  - Tagged **proxy**: these are completion rates of different age cohorts, not one cohort followed over time.
  - The design's 54%/38% mock values are replaced.
- **Gender gap view** (primary/secondary toggle):
  - Nigeria state GPI from UBEC enrolment by sex.
  - Girls' and boys' public **enrolment ratios** = public enrolment ÷ population of that sex. Tagged **proxy**, because they are public-only and gross rather than net.
  - Zone averages.
- **Retention-risk ranking.**
  - Index = average percentile of: completion drop, JSS out-of-school rate, gender gap, primary out-of-school density, learners per teacher.
  - Every component is shown and the index runs 0–100.
- **Scenario hook.** "Model retention gains" opens the Planner with the **retention target** preset.

### 3. Retention as a scenario target (Planner)

- A new **"Retention target"** preset and objective weight for the JSS level.
- Weights places by each state's retention-risk (completion drop + JSS out-of-school), using the existing weight term with a new parameter `retention_weight`. The parameter is labelled as a policy choice.
- **Reported:**
  - JSS places created for out-of-school 12–14-year-olds.
  - **Retention gain (proxy)** = new JSS places ÷ the state's Primary 6 completers, tagged proxy.
  - Learners per JSS classroom before and after. Classrooms are the JSS bottleneck at 64.3 per room against 29.5 per teacher.

### 4. Gender in the stress score and all rankings

- **Stress score** (Command Centre "most underserved", drill-down).
  - Average percentile of learners per teacher, learners per classroom, out-of-school rate **and gender gap \|1 − GPI\|**.
  - The components are listed in the caption.
- **Rankings.**
  - A GPI column in: top-5 underserved, retention risk, sustainability targeting, drill-down LGAs (state value inherited and labelled), and agent `get_gap_summary` outputs.

### 5. Sustainability Targeting (core; rebuild of the current module)

- **Score (0–100), three components, each the average percentile of published inputs:**

  | Component | Inputs |
  |---|---|
  | **Dropout risk** | completion drop (pp), JSS out-of-school rate, gender gap |
  | **Resource pressure** | learners per teacher, learners per classroom, learners without a Basic Science textbook (UBEC 2022) |
  | **Learner volume** | public primary + JSS enrolment, as a share of the maximum |

  - Equal weights by default, with sliders.
  - **Optional** extra layer, off by default: flood exposure (NIHSA 2026). It is kept as context because it links sustainability curricula to climate risk.
- **"Why this place?"** shows each component's points for the selected state.
- **Rollout model** (all assumptions on sliders, documented in the README):

  | Assumption | Default | Range | Status |
  |---|---|---|---|
  | Textbooks per learner | 3 | 1–6 | Assumption |
  | Reuse cycles per book | 3 | 1–6 | Assumption |
  | Cost per textbook | ₦1,500 | ₦800–3,000 | Assumption (no official price found) |
  | Paper per textbook | 0.25 kg | 0.15–0.4 | Assumption |
  | Rollout budget | ₦1.5B | ₦0.5–10B | Policy input |

  - **Learners reached** (first cycle) = budget ÷ (books per learner × cost per book).
  - It is allocated to states in score order, up to a coverage ceiling.
- **Waste avoided** (SDG 12.5):
  - textbooks not newly printed = learners × books per learner × (reuse cycles − 1);
  - ₦ avoided = that × cost per book;
  - paper avoided (tonnes) = that × kg per book ÷ 1,000.
  - Labelled **assumption-based**.
- **Targeted vs spread evenly.**
  - The same budget is split equally across the 37 jurisdictions, and score-weighted reach and cost per learner are compared.
  - The design's "+48%" mock is replaced by the computed value.

### 6. Navigation and design (Stitch v2)

- **Navigation (design order):**

  | Section | Pages |
  |---|---|
  | Overview | Command Centre · Global Lens |
  | Plan | Retention and Gender · Scenario Planner · Sustainability Targeting · Ask Klasora |
  | Evidence | Impact · Data and Method |

  - Impact & Method splits into **Impact** and **Data and Method**.
  - The State drill-down stays reachable from a **"Select state"** control in page headers, as in the design, rather than from the navigation.
- **New badges** for data quality: *carried forward*, *sparse*, *proxy*, *synthetic/modelled*, *missing in source*. Every global figure carries one.
- The design's sample numbers are replaced by sourced values everywhere.

### 7. Agent layer

- **New tools:**
  - `global_benchmark(country, peer_group, indicator)`;
  - `retention_risk_ranking(top_n)`;
  - `plan_sustainability_rollout(budget, books_per_learner, reuse_cycles, cost_per_book, …)`, replacing `plan_sustainability_kits`;
  - gender columns in `get_gap_summary`.
- **Demo questions:** add a global one ("How does Nigeria compare with its peers on learning-adjusted schooling?"). Re-record all of them at feature freeze.

## v3.4 Data gaps (documented, never imputed)

| Gap | Where it bites | Handling |
|---|---|---|
| Nigeria absent from out_of_school_children (P) | Global out-of-school benchmark | Show "No data in source"; external MICS 2021 / UNICEF figure beside it, tagged *external, different method* |
| Nigeria primary net enrolment ends 2010; no secondary (P) | Global access and gender benchmark | Use 2010 with year shown, tagged *sparse/old*; secondary marked *missing*; Nigeria state GPI from UBEC 2022 used for in-country analysis |
| Nigeria LAYS 2018 = 2020 (P) | LAYS benchmark | Tag *carried forward*; benchmark on 2018 or state both years |
| Pre-1990 gender_edu_gap rows look modelled (P) | Trends | Excluded; count reported in notebook 07 and Data and Method |
| basic_edu_share only 2015/2020 (P) | Trend | Two-point change only; no interpolation |
| No true cohort retention data for Nigeria | Retention funnel | Completion rates of different cohorts, tagged **proxy** |
| Public-only enrolment by sex (UBEC) | Gender ratios | Tagged **proxy (public, gross)** |
| No official textbook price or weight | Waste avoided | Assumptions with ranges; sensitivity in notebook 06 |
| LGA figures modelled (existing) | Drill-down | Already tagged *modelled* |

## v3.5 Schedule (from approval)

| When | Work | Exit |
|---|---|---|
| Sat 16:00–17:00 | Ingest the 4 provided files (as soon as they're in `data/raw/provided/`); profile coverage; data-quality tags; peer groups; SOURCES/README entries | Profiling table + gap list confirmed |
| Sat 17:00–20:00 | Global Lens: benchmarking, clustering (notebook 07), page | Page + notebook run from committed data |
| Sat 20:00–22:30 | Gender in stress score + rankings; Retention and Gender page; retention target in Planner | Tests for index components + scenario |
| Sat 22:30–Sun 02:00 | Sustainability Targeting rebuild (score, rollout, waste avoided, targeted vs even) | Tests: budget, monotonicity, waste formula |
| Sun 02:00–04:00 | Navigation/badges per design; split Impact / Data and Method; agent tools | All views render at all levels |
| Sun 04:00–09:00 | README (assumptions table), IMPACT_ASSESSMENT + PROJECT_DOCUMENTATION update, app guide refresh | Docs reference every metric |
| Sun 09:00–15:00 | Hardening, screenshots, deck figures, demo re-record at 15:00 freeze | Feature freeze 15:00 |

**Cut line (v3), dropped in this order:**
1. Flood layer in targeting (keep as text only).
2. Custom peer group.
3. Global gender trend chart (keep the latest-value benchmark).
4. Retention target preset (keep the retention page and the JSS level).
5. Clustering (keep peer benchmarking).

**Never cut:** visible use of the four provided datasets, data-quality tags, the sustainability score and waste-avoided metric, gender in rankings.

## v3.6 Decisions I need from you

1. **Peer groups.** If the provided files have no region or income field, may I use the World Bank country classification (external, cited) for Sub-Saharan Africa, low income and lower-middle income? Recommended: yes.
2. **Sustainability score.** Use your three components (dropout risk, resource pressure, learner volume) as the core, and keep flood exposure as an **optional, off-by-default** layer? Recommended: yes. Alternative: drop flood entirely.
3. **Provided files.** Please place the four CSVs in `data/raw/provided/`. The Drive folder needs a Google sign-in I can't use from here.

---

## Revision log (v1 → v2)

These are issues I found on a second pass through v1. They are fixed in the sections below.

| # | Issue in v1 | Fix in v2 |
|---|-------------|-----------|
| 1 | **Scope mismatch.** The out-of-school (OOS) definition covered ages 6–14 (primary + JSS), but the teacher data (UBEC shortage 194,876, learner-teacher ratio (LTR) figures) is public **primary** only. | The model scope is **public primary**. I check the age band of the OOS figure and rescale or flag it if it doesn't match (§0, §c). |
| 2 | **Hope-Edu "500,000 teachers empowered" was used as a hiring cap.** It refers to training, not new posts. | Hiring-cap preset = the UBEC primary teacher shortage (194,876). Hope-Edu teacher training is not modelled. The 1.5M children target is a **benchmark** to compare against, not a constraint (§d). |
| 3 | **Supply ≠ enrolment.** "Children reached" treated every new seat as a child enrolled. Children are kept out of school by poverty, distance and insecurity, not only by a lack of seats. | Separate metrics: *school places created* (optimiser output) and *expected additional enrolment* = uptake factor ρ × places. ρ is a labelled assumption with low/base/high values (§d, §f). |
| 4 | **Budget mixed one-year teacher pay with classroom capital cost.** | Planning horizon H (years) added: teacher cost = H × annual cost (§d). |
| 5 | **The objective ignored existing overcrowding.** All new teachers would go to new OOS places, none to Kano-style 88:1 classes. | New variable for teachers that reduce existing overcrowding. A policy slider trades off access (places for OOS children) against quality (overcrowding relief) (§d). |
| 6 | **Cross-state teacher redeployment is unrealistic.** Primary teachers are employed by the states (SUBEBs). Redeployment within a state needs LGA teacher counts, which are only modelled. | Redeployment is **within-state only**, capped at a share of surplus. It is labelled "illustrative, rests on modelled LGA data". At state level the redeployment toggle is disabled (§d, §h). |
| 7 | "idle_classrooms" was undefined, and its data source was unknown. | Defined as derived surplus S^C. Formulas for every derived quantity (§d). |
| 8 | A gap computed against a 40:1 target won't match UBEC's official shortage figure. | The national policy norm (35:1 for primary, to verify) is the default. Notebook 04 **reconciles** the model's gap with UBEC's 194,876 and reports the difference (§d). |
| 9 | A Hope-Edu "13,000 classrooms only" scenario reaches **zero** OOS children without teachers. Fine as an insight, fatal as a surprise in the demo. | The demo preset pairs classrooms with teachers. The classroom-only result is shown deliberately as an insight ("buildings without teachers reach no one") (§i). |
| 10 | **API key exposure.** A public Streamlit app holding our key lets anyone spend our credits. | Live mode needs a passcode (from Streamlit secrets), with a per-session call cap and `max_tokens` limits. The public default is offline mode (§e). |
| 11 | **Cached agent text could go stale** if data or parameters change after recording. | Re-record at feature freeze. A test asserts cached tool outputs match a fresh run (§e). |
| 12 | The exact-match number post-check would false-flag rounded numbers ("about 1.2M", "%"). | Tolerance matching with unit normalisation. It warns only and never blocks (§e). |
| 13 | **The video was recorded before code freeze**, so it could show a different app. | A **feature freeze at Sun 15:00** comes before recording at 16:00. Only bug fixes after 15:00 (§b). |
| 14 | The optimiser was blocked on data until Saturday evening, and teammates had no Saturday tasks. | A **data contract** (processed schema + fixture) is set in M0 so the optimiser is built in parallel. There are three parallel tracks, with explicit go/no-go gates (§b). |
| 15 | Notebooks depended on raw files that aren't committed (GitHub limit: 100 MB per file). | Committed processed data + `scripts/fetch_data.py` with checksums. Notebooks can start from committed intermediates (§a, §g). |
| 16 | Heavy geospatial dependencies (rasterio etc.) would slow or break Streamlit Cloud. | Split dependencies: `requirements.txt` (app, slim) and `requirements-dev.txt` (data pipeline). Removed `runtime.txt`; the Python version is set in Cloud settings (§a). |
| 17 | PuLP's bundled CBC binary is a deploy risk. | **scipy `milp`/`linprog` (HiGHS)** is the primary solver, with no extra binaries (§d). |
| 18 | The demo hook asserted a "state with idle capacity" before any data showed one. | The hook is conditional on what the data shows (§i). |
| 19 | Unverified claims ("relaxation gap is small"). | Changed to "measured and reported" (§d). |
| 20 | The `synthetic_/` folder name was awkward. | Folder `data/synthetic/`, columns prefixed `synthetic_`. LGA downscaled figures are labelled **modelled** (§a, §c). |
| 21 | The sustainability-literacy gap is named in the track problem, but the module was the first thing cut. | It remains stretch, but there is a **minimal 1.5h version** (a static, sourced materials panel) if time allows, and it is in the deck roadmap either way (§b). |
| 22 | The schedule assumed a 10:30 start. | Times shift with approval. Any slip comes out of M5/M6, **never** out of sleep or the submission buffer. |

---

## 0. Decisions and assumptions

| Item | Decision |
|------|----------|
| Team | Team Future Imagined, 2–3 people. Roles: **Lead** (engineering), **Data** (analysis/notebooks), **Pitch** (design/deck/video). Member names still needed for slide 1. |
| Deploy | Streamlit Community Cloud from the public GitHub repo; local run as a fallback. |
| API key | Available. **Offline mode is the default**; live mode is behind a passcode. Model `claude-sonnet-5-5` (fast, cheaper), configurable via `KLASORA_MODEL`. |
| Scope | **Public primary education**. Primary unit: **state (36 + FCT)**, real data. **LGA (774)** is a modelled drill-down layer, built if the Sat 15:00 gate passes. |
| OOS definition | Primary-age OOS. UNICEF ~10.2M is the headline **once its age band is verified**. If it covers a wider band, I use the primary-age component, or state the mismatch. The ~20M figure is a sensitivity note only. |
| Evidence figures | Every figure (31.8M learners, 592,077 teachers, 53.8:1, 194,876 shortage, Kano/Katsina ratios, 60.1:1 learner-classroom ratio) is **unverified until it has a row in `data/SOURCES.md`** with URL, vintage and access date. Anything unverifiable gets dropped. |
| Outputs | Always framed as **scenarios under stated assumptions**, never predictions. |

---

## a. Architecture and repo structure

**Principle:** deterministic core, LLM as a thin interface. The agent can only call tools; every number originates in Python.

```
raw data → processed tables → gap model → optimiser → impact metrics ─┬→ Streamlit UI
                                                                      └→ agent tools → Claude (live) / cached replay (offline)
```

```
klasora/
├── README.md  PLAN.md  STATUS.md  LICENSE
├── requirements.txt          # app only: streamlit, pandas, numpy, scipy, pydeck, plotly, anthropic, python-dotenv
├── requirements-dev.txt      # pipeline: geopandas, rasterio, rasterstats, pdfplumber, jupyter, pytest
├── .env.example  .gitignore  .streamlit/config.toml (theme)  .streamlit/secrets.toml.example
├── app/
│   ├── streamlit_app.py      # page title + header "Klasora"; mode badge (offline/live); data-integrity banner
│   ├── pages/                # 1_Map_and_Gaps · 2_Scenario_Builder · 3_Compare · 4_Ask_Klasora · 5_Impact · 6_Methodology_and_Data
│   └── components/           # map, impact panel, provenance tooltip, synthetic/modelled banner
├── klasora/                  # importable package, no Streamlit imports
│   ├── config.py             # targets, cost params (low/base/high), presets, vintages: single source of truth
│   ├── schema.py             # data contract for processed tables (column names, units, provenance fields)
│   ├── data/                 # loaders + validators
│   ├── model/gaps.py         # derived gaps and surpluses
│   ├── optimiser/            # baselines.py (proportional, greedy), lp.py (scipy HiGHS), scenarios.py
│   ├── impact/metrics.py
│   └── agent/                # tools.py, loop.py, prompts.py, replay.py, numcheck.py
├── data/
│   ├── README.md  SOURCES.md # every dataset: URL, licence, vintage, access date, transformation, used-for
│   ├── raw/                  # small raw files committed; large ones via scripts/fetch_data.py (+ checksums)
│   ├── processed/            # state_master.csv, lga_master.csv (committed)
│   ├── synthetic/            # modelled/synthetic only; every column prefixed synthetic_
│   ├── fixtures/             # tiny hand-made dataset matching schema.py (tests + parallel dev)
│   └── demo_cache/           # recorded agent sessions (JSON)
├── notebooks/                # 01_cleaning · 02_eda · 03_gap_model · 04_optimiser_validation_and_reconciliation · 05_sensitivity
├── scripts/                  # fetch_data.py · build_processed.py · record_demo_cache.py · compress_video.sh
├── docs/                     # PROJECT_DOCUMENTATION.md · IMPACT_ASSESSMENT.md · deck/ · demo/ · screenshots/
└── tests/                    # constraints hold, metric arithmetic, baselines, cache freshness, numcheck
```

- Notebooks, app and agent import the **same package**, so numbers are identical everywhere.
- Every processed row carries `source_id`, `vintage` and `is_modelled`, so the UI can show provenance on hover.
- Map: pydeck GeoJSON choropleth (Carto basemap, no token needed), geometry simplified to under ~5 MB. Fallback: Plotly state choropleth.

---

## b. Timeboxed schedule (WAT)

Three parallel tracks. Each milestone ends with a **commit** and an update to **STATUS.md**. Times assume approval around 11:00 Sat.

| When | Lead | Data | Pitch |
|------|------|------|-------|
| **Sat 11:00–12:00** | **M0 Scaffold:** `git init`, repo skeleton, `schema.py` data contract, fixture data, "Klasora" Streamlit stub, public repo pushed, STATUS.md | Start evidence verification + downloads | Brand (colours, logo wordmark), deck template |
| **Sat 12:00–16:00** | **M2a Optimiser on fixtures:** gaps, baselines, LP, tests | **M1 Data:** SOURCES.md, state master table first. **Report manual-fetch needs by 12:30.** | Slides 1–4 (problem, context) with verified numbers only |
| **Sat 15:00 GATE** | **Go/no-go on LGA layer:** go only if boundaries, GRID3 points and population are all in hand. Otherwise state-only, and LGA moves to the cut line. | | |
| **Sat 16:00–20:00** | **M2b** Optimiser on real state data; reconciliation with UBEC shortage | LGA modelled layer (if go), notebooks 01–03 | Demo script draft, screenshot slots |
| **Sat 20:00–23:30** | **M3 App v1:** map, sliders, impact panel, banners. **Deploy to Cloud tonight.** | EDA charts for the deck; sensitivity inputs | Review app as a non-engineer; UX notes |
| **Sat 23:30–03:00** | **M4 Agent:** tools, loop, show-working panel, passcode, replay, numcheck | Notebooks 04–05 | Deck slides 5–9 |
| **Sun 03:00–07:00** | **M5 early:** compare page, LGA polish, sustainability-literacy minimal module if ahead | Sensitivity analysis | Deck slides 10–12 draft |
| **Sun 07:00–11:00** | Hardening, end-to-end testing on the deployed app, cold-start tests | IMPACT_ASSESSMENT.md draft | Deck polish, rehearsal |
| **Sun 11:00–13:00** | **M5** Compare page; impact panel final | **IMPACT_ASSESSMENT.md** | Deck slides 10–12 |
| **Sun 13:00–15:00** | **M6** README, Methodology page, fresh-clone test, record demo cache | Notebooks re-run top to bottom; data README | PROJECT_DOCUMENTATION.md draft (with Lead) |
| **Sun 15:00** | **FEATURE FREEZE.** Re-record demo cache, run tests, tag `v1.0-rc`. Only bug fixes after this. | | |
| **Sun 15:00–17:00** | Bug fixes; support recording | Final number cross-check: deck ↔ app ↔ SOURCES | **M7 Record video at 16:00**, compress, check size; export deck PDF |
| **Sun 18:00** | **CODE FREEZE**, tag `v1.0-submission` | | |
| **Sun 18:00–20:00** | **Submit:** open every link logged out/incognito, upload, keep a screenshot of the portal receipt. 20:00–22:00 is buffer only. | | |

**The team chose to work straight through with no sleep block (decided Sat 28 Nov).** Mitigations for fatigue: the 15:00 feature freeze and 18:00 code freeze stay fixed; high-risk changes are made before 03:00; after 03:00 every change must pass the test suite and be re-checked on the deployed app. If we fall behind, slack comes out of M5/M6 scope, **never** out of the feature freeze or the submission buffer.

### Cut line (drop in this order)
1. Sustainability-literacy module. Minimal version (≈1.5h): a static, sourced panel of climate/resource-use teaching materials, attached to the states the optimiser prioritises, built only if M5 finishes early.
2. LGA layer → state-only (the 15:00 gate may already do this)
3. Redeployment (falls away automatically with the LGA layer)
4. Sensitivity notebook → one table in the impact doc
5. LP → greedy baseline behind the same interface
6. Compare page → static comparison table
7. Live agent → offline replay only, labelled honestly

**Never cut:** data-integrity labelling, SOURCES.md, README quickstart, deployed working app, demo video, deck PDF, the submission buffer.

---

## c. Data acquisition checklist

A failed download gets one retry and one alternate route. After that, I name the exact file and URL for you to fetch manually.

| # | Dataset | Source | Format | Join key | Risk | Fallback |
|---|---------|--------|--------|----------|------|----------|
| 1 | Admin boundaries (state ADM1, LGA ADM2) | geoBoundaries NGA / GRID3 via HDX | GeoJSON | `state_code`, `lga_code` + normalised names | LGA name spelling mismatches between sources | Hand-built crosswalk CSV; ADM1 only |
| 2 | School locations | GRID3 Nigeria Education Facilities (HDX `nigeria-education-facilities`) | CSV/GeoJSON | spatial join → LGA | Size; field completeness; licence (expected CC BY, confirm) | State counts from UBEC Digest |
| 3 | Primary-age population | WorldPop age/sex structure (ages 5–9 + 10–14 rasters, or admin-level tables) | GeoTIFF / CSV | zonal stats → LGA/state | Large rasters, slow download; heavy dependencies | Admin-level totals × primary-age share from national census projections (labelled modelled) |
| 4 | Public primary teachers, learners, classrooms by state | UBEC Digest / 2022–23 National Personnel Audit (ubec.gov.ng); education.gov.ng ratio tables 2013–16 (**older vintage, labelled**) | PDF tables | state name | PDF parsing; site downtime; mixed vintages | Manual transcription of 37 rows, with page numbers recorded |
| 5 | Out-of-school by state | UNICEF MICS 2021 published state tables (OOS **rates**), UNICEF Nigeria reports | PDF/XLSX | state | Rates, not counts; microdata needs registration | **Use published tables.** Count = rate × primary-age population. Reconcile the national sum against UNICEF's headline and report the difference. |
| 6 | Policy presets | Hope-Edu reform targets (13,000 classrooms; 1.5M children) | Text | n/a | Definitions vary by source | Editable presets and benchmarks, cited |
| 7 | Cost parameters | UBEC intervention unit costs, BudgIT, state budgets, CONPSS teacher salary scale | PDF/text | n/a | Likely no clean figure | Labelled assumptions with low/base/high values, editable in the UI |
| 8 | Context (SSA completion rates) | UN SDG Report 2026 | Text | n/a | Context only | Cited in deck only |

**Honesty note (in README, UI banner and deck).** Teacher, classroom and OOS counts are published at **state** level. LGA figures are **modelled**: state totals allocated by GRID3 school counts and population share, stored in `synthetic_` columns. They are a planning illustration, not measurements. Every downstream LGA result (including redeployment) inherits that label.

---

## d. Optimiser formulation

**Solver:** scipy `milp` (HiGHS); `linprog` relaxation plus a rounding/repair pass if `milp` is slow. Unit set *i* = states (or LGAs).

**Inputs per unit:** enrolled learners `L_i`, teachers `T_i`, classrooms `C_i`, primary-age OOS `O_i`, access score `a_i ∈ [0,1]` (higher = better access), state `s(i)`.

**Parameters** (all in `config.py`, all labelled **ASSUMPTION** in the UI unless sourced)

| Symbol | Meaning | Default |
|--------|---------|---------|
| τ_T | Target learners per teacher | National Policy on Education primary norm (believed 35:1; **verify**) |
| τ_C | Target learners per classroom | Policy norm, **verify** |
| ρ | Enrolment uptake per place created | low/base/high, labelled assumption |
| H | Planning horizon (years) | 3 |
| κ_C | Cost per classroom (capital) | Sourced or labelled assumption |
| κ_T | Annual cost per new teacher | Sourced from the salary scale, or labelled assumption |
| κ_R | One-off cost per teacher redeployed | Labelled assumption |
| m | Max share of a unit's surplus that may be redeployed | 0.3 |
| λ | Equity weight toward low-access units | 0 by default (slider) |
| μ | Access ↔ quality weight | Policy slider, 0–1 |
| B, N_C, N_T | Budget, classroom cap, new-teacher cap | Presets: Hope-Edu 13,000 classrooms; N_T = UBEC shortage 194,876 |

**Derived quantities**
- Existing overcrowding (teachers needed for current learners): `E_i = max(0, L_i/τ_T − T_i)`
- Teacher surplus: `S^T_i = max(0, T_i − L_i/τ_T)`
- Classroom surplus: `S^C_i = max(0, C_i − L_i/τ_C)`
- Weight: `w_i = 1 + λ(1 − a_i)`

**Decision variables (≥ 0)**
- `t_i` new teachers hired in unit *i*
- `c_i` new classrooms built in unit *i*
- `r_ji` teachers redeployed from *j* to *i*. Allowed only if `s(j) = s(i)`, `S^T_j > 0` and `E_i > 0` or `O_i > 0`. **At state level, `r ≡ 0`.**
- `u_i` teachers assigned to relieve existing overcrowding
- `y_i` new school places filled by currently out-of-school children

**Objective (maximise)**
`Σ_i w_i · y_i  +  μ · τ_T · Σ_i u_i`
(both terms in children: OOS places created, plus existing learners brought to the target ratio)

**Constraints**
1. `y_i ≤ O_i` (no more places than OOS children)
2. `y_i ≤ τ_C · (c_i + S^C_i)` (each place needs a classroom seat)
3. `u_i + y_i/τ_T ≤ t_i + Σ_j r_ji − Σ_k r_ik + S^T_i` (teacher balance)
4. `u_i ≤ E_i`
5. `Σ_k r_ik ≤ m · S^T_i` (redeployment source cap)
6. `κ_C Σ c_i + H κ_T Σ t_i + κ_R Σ r_ji ≤ B` (budget)
7. `Σ c_i ≤ N_C`, `Σ t_i ≤ N_T` (policy caps)
8. `t_i, c_i, r_ji` integer (MILP; relaxation gap is measured and reported)

**Validation (notebook 04)**
- Check constraint satisfaction.
- Reconcile the model's national primary teacher gap (`Σ E_i`) with UBEC's 194,876 and report both and the reason for any difference (norm used, vintage).
- Compare Klasora against the baselines at an equal budget.
- Classroom-only scenario: with no new teachers and no surplus, `y = 0`. This is reported as a finding, not a bug.

**Baselines:** (a) proportional-to-primary-age-population allocation; (b) greedy ranking by `O_i + τ_T·E_i`. Klasora's claim is the **improvement over these at equal cost**.

**Limitations (stated in app and docs):** single-period, linear costs, no travel/insecurity constraints beyond the access weight, uptake is a single parameter, classroom overcrowding of existing learners is not optimised (reported only).

---

## e. Agent tools and offline demo mode

**System prompt rules:**
- Every number must come from a tool result in this conversation.
- State assumptions and data vintage.
- Say "scenario", not "prediction".
- If a tool can't answer, say so.

| Tool | Inputs | Output |
|------|--------|--------|
| `get_gap_summary` | `level`, `metric` (`oos` \| `teacher_gap` \| `classroom_gap` \| `ltr`), `top_n`, `state?` | Ranked rows + vintage + `is_modelled` flags |
| `get_unit_profile` | `unit_id` | All inputs for one unit, with per-field provenance |
| `run_scenario` | `budget_ngn`, `max_classrooms`, `max_new_teachers`, `redeploy`, `equity_weight`, `quality_weight`, `uptake`, `horizon_years`, `cost_overrides?` | `scenario_id`, top-N allocation, totals, `places_created`, `expected_enrolment`, `ltr_before/after`, `cost_per_place`, `cost_per_expected_child`, `teachers_redeployed`, `waste_avoided_ngn`, `assumptions_used` |
| `compare_scenarios` | `scenario_ids[]` | Side-by-side metrics + deltas |
| `compare_to_baselines` | `scenario_id` | Klasora vs proportional vs greedy |
| `explain_assumptions` | none | Parameters, sources, vintages, modelled flags |

- Scenarios are deterministic and keyed by a hash of their inputs, so a `scenario_id` is reproducible across sessions and replays.
- **Show working:** each tool call with inputs and raw output, in an expander under each answer.
- **Number check (`numcheck.py`):** extracts numbers from the answer, normalises them (k/M/%, commas, rounding to 2 significant figures) and matches them against the turn's tool outputs. An unmatched number triggers a visible warning and a log entry, but is never blocked.

**Modes**
- `KLASORA_MODE = offline | live | auto`.
- Public deployment defaults to **offline**.
- **Live** needs `ANTHROPIC_API_KEY` plus the passcode from `st.secrets`. Limits: per-session cap of 15 calls, a `max_tokens` limit, and a tool-loop limit of 6 iterations.
- Any API error falls back to offline automatically, with a notice.

**Offline replay**
- `scripts/record_demo_cache.py` runs the 5 scripted demo questions live and saves full transcripts.
- On replay, the **tool calls are re-executed** against the current optimiser and shown fresh. The recorded narrative text is shown with a badge: *"Offline demo: recorded answer; tool outputs recomputed live."*
- `tests/test_cache_fresh.py` fails if recomputed tool outputs differ from the recorded ones, so we must re-record after any change. The cache is re-recorded at the 15:00 feature freeze.
- Free-form questions in offline mode get a polite "live mode required" message plus the 5 suggestion chips.

---

## f. Impact metrics

All metrics are computed in `klasora/impact/metrics.py`, unit-tested, and shown with their formulas on the Methodology page. All are **scenario estimates**.

| Metric | Formula |
|--------|---------|
| School places created for OOS children | `P = Σ y_i` |
| Expected additional enrolment | `ρ · P`, shown as a low/base/high band |
| Learners brought to the target ratio | `τ_T · Σ u_i` |
| LTR before → after (national, per state, worst 10) | `L_i/T_i` → `(L_i + y_i) / (T_i + t_i + Σ_j r_ji − Σ_k r_ik)` |
| Teachers redeployed (modelled LGA layer only) | `Σ r_ji` |
| Idle classroom seats used | `Σ_i min(y_i, τ_C·S^C_i)` |
| Cost per place / per expected child | `Total cost / P`, `Total cost / (ρ·P)`, split into capital and recurring |
| **Resource waste avoided (SDG 12)** | `[Σ r_ji · (H·κ_T) − Σ r_ji · κ_R]` (hires avoided by redeploying, net of moving cost) `+ [idle seats used / τ_C] · κ_C` (classrooms not built because idle ones were used) |
| Efficiency vs baseline | `P(Klasora) − P(baseline)` and `(ρ·P)` per ₦1bn, at equal budget |
| ~~Benchmark vs Hope-Edu 1.5M~~ | **Dropped (Sat 11:30):** the 1.5M target counts children *completing non-formal education*, not places created, so it is not comparable (see EV_HOPE_EDU in data/SOURCES.md). |

`IMPACT_ASSESSMENT.md` also defines **real-world monitoring metrics** a ministry would track after deployment: enrolment change in targeted units, LTR change, utilisation of redeployed staff and new classrooms, and actual cost per child. These are kept clearly separate from the modelled estimates above.

---

## g. Deliverables checklist

| # | Deliverable | Location | Owner | Due | ✓ |
|---|-------------|----------|-------|-----|---|
| 1 | Working prototype, live URL, offline mode works without a key | `app/`, Streamlit Cloud | Lead | v1 Sat 23:30 / final Sun 15:00 | ☐ |
| 2 | Public repo `klasora` + README (5-min quickstart, deploy steps, architecture, limitations, licences) | GitHub | Lead | Sun 15:00 | ☐ |
| 3 | Datasets documented (raw via fetch script + checksums; processed committed; synthetic/modelled flagged) | `data/README.md`, `SOURCES.md` | Data | Sat 16:00, final Sun 15:00 | ☐ |
| 4 | Notebooks: cleaning, EDA, gap model, optimiser validation + reconciliation, sensitivity. Run top to bottom from committed data. | `notebooks/` | Data | Sun 15:00 | ☐ |
| 5 | Impact assessment with defined metrics | `docs/IMPACT_ASSESSMENT.md` | Data + Lead | Sun 13:00 | ☐ |
| 6 | Deck PDF, ≤12 slides, **Team Future Imagined + all member names** on slide 1 | `docs/deck/klasora_deck.pdf` | Pitch | Sun 16:30 | ☐ |
| 7 | Demo video **<10 MB**: 720p, H.264 CRF ~30, mono AAC 64k, target 8–9 MB. Uploaded to the portal and committed to the repo. | `docs/demo/klasora_demo.mp4` | Pitch | Sun 17:00 | ☐ |
| 8 | Project documentation: problem, methodology, solution, expected outcomes, limitations | `docs/PROJECT_DOCUMENTATION.md` | Lead + Data | Sun 15:00 | ☐ |
| ✓ | Final check: every link opens logged out; repo public; app wakes from cold start; file sizes OK; numbers match across deck, app and docs | portal | All | Sun 19:00 | ☐ |

**Still needed from you:** member names (by Sun 15:00), and any portal-specific submission fields.

---

## h. Top 8 risks and mitigations

| # | Risk | L / I | Mitigation |
|---|------|-------|------------|
| 1 | LGA data is modelled, and judges may read it as fabricated | High / High | State-level real-data core; LGA labelled "modelled" in UI, README and deck; 15:00 go/no-go gate; method presented transparently |
| 2 | Downloads blocked or slow (HDX, UBEC, WorldPop) | Med-High / High | Manual-fetch list by 12:30; one retry; state tables are small enough to transcribe by hand |
| 3 | Evidence figures wrong, or mismatched age bands/vintages (e.g. OOS age band vs primary scope) | Med / High | Primary scope fixed; every figure has a SOURCES row; reconciliation in notebook 04; unverifiable figures dropped |
| 4 | Live demo failure (network, key, cold start) | Med / Critical | Offline default with recomputed tools; app warmed 10 min before; local instance ready; video as last resort |
| 5 | Agent states an unsupported number | Med / High | Strict prompt; numcheck warning; visible tool trace; cache-freshness test |
| 6 | Shaky cost assumptions undermine cost-per-child | High / Med | Low/base/high values, editable; headline claims lean on **relative** gains vs baselines at equal budget |
| 7 | Public app burns our API credits | Med / Med | Passcode, call caps, `max_tokens` limit, offline default |
| 8 | Submission mistakes (video ≥10 MB, private repo, missing names, 22:00 lock) | Med / Critical | Checklist at 19:00, incognito link test, submit by 20:00, local copies of every file, portal receipt screenshot |

Also tracked: Streamlit Cloud memory limits (slim requirements, cached loads, simplified geometry) and dataset licence attribution (README).

---

## i. Demo script (3 min) and deck outline

### Demo script
| Time | Beat |
|------|------|
| 0:00–0:25 | **Hook:** the gap between the most and least crowded states, using the real figures from our data (e.g. Kano ~88:1 if verified). Name Klasora, show the tagline. |
| 0:25–0:55 | **Map:** switch between OOS and teacher gap; point at the provenance tooltip and the "modelled" banner. |
| 0:55–1:20 | **Insight:** the Hope-Edu "13,000 classrooms only" preset places almost no children, because buildings without teachers reach no one. |
| 1:20–1:55 | **Scenario builder:** add teachers within budget, move the access↔quality slider, (LGA layer: redeployment on). Show places, expected enrolment band, LTR change and cost per child; compare vs baseline. |
| 1:55–2:35 | **Ask Klasora:** "Where should 13,000 new classrooms and the teachers to staff them go to reach the most out-of-school children?" Open "Show working" to show the tool calls and raw outputs. |
| 2:35–2:50 | **Impact:** gain vs baseline, waste avoided (SDG 12), progress vs the 1.5M benchmark. |
| 2:50–3:00 | **Close:** any country with state-level education data can plug in; next steps. |

### Deck (≤12 slides)
| # | Slide | Criterion |
|---|-------|-----------|
| 1 | Klasora + tagline; **Team Future Imagined**; all member names | Pitch |
| 2 | Problem: OOS children, overcrowded classrooms, misallocated resources (verified numbers) | Problem relevance 20% |
| 3 | What exists (GRID3/UBEC siting) and the gap we fill: joint allocation + cost + agent | Problem relevance, Innovation |
| 4 | Solution in one picture | Innovation 20% |
| 5 | Architecture: data → gaps → optimiser → metrics → UI/agent | Technical 20% |
| 6 | Data and integrity: sources, vintages, modelled vs measured | Technical |
| 7 | Optimiser: what it decides, what it trades off (access vs quality), validation vs UBEC | Innovation, Technical |
| 8 | Product: map, scenario, compare screenshots | UX 10% |
| 9 | Agent: plain-English question → transparent tool calls | Innovation, UX |
| 10 | Results: Klasora vs baselines at equal budget; "classrooms without teachers" insight | Impact 20% |
| 11 | Impact metrics, SDG 12 waste avoided, scalability path (other states/countries, ministry pilot) | Impact & scalability |
| 12 | Limitations, roadmap (sustainability-literacy module, LGA data partnership), ask | Pitch 10% |

---

## Process once approved
- Build in milestone order, commit after each milestone, keep STATUS.md current (done / in progress / blocked / manual fetch needed).
- No secrets in git (`.env` and `.streamlit/secrets.toml` gitignored; a quick secret grep before every push).
- Every number in the app or deck traces to `SOURCES.md` or a function in `metrics.py`.
