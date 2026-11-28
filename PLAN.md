# Klasora: Build Plan (v2, awaiting approval)

*Where every classroom finds its light.*
**Team Future Imagined** · 10Analytics Global Hackathon 2026 · SDG 12 · Education track
Hard deadline: **Sun 29 Nov 2026, 22:00 WAT** (portal auto-locks). Code freeze Sun 18:00. Submit by Sun 20:00.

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
