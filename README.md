# Klasora

*Where every classroom finds its light.*

**Team Future Imagined** · 10Alytics Global Hackathon 2026 · SDG 12 (Responsible Consumption and Production) · Education track

**Team:** Azeez Aremu (Team Lead), Odusanya Uthman, Kojo Gankui

**Live app:** https://klasora.streamlit.app/ · **Repo:** https://github.com/Ajibson/Klasora

**Documentation:** [Project documentation](docs/PROJECT_DOCUMENTATION.md) · [Impact assessment](docs/IMPACT_ASSESSMENT.md) · [Data sources](data/SOURCES.md)

Klasora is a decision-support tool for education planners. It does four things:

1. **Benchmarks Nigeria globally** on the four datasets provided for the track: access, learning quality, out-of-school children and gender parity.
2. **Decides where Nigeria's next public teachers and classrooms should go**, and where idle teachers can be redeployed, to reach the most children per naira. This is the main contribution.
3. **Targets primary-to-secondary retention and gender gaps.**
4. **Pinpoints where sustainability curricula and reusable learning materials do the most good**, and estimates the waste that reuse avoids.

Officials can ask questions in plain English. A Claude agent answers by calling the same deterministic code and shows every step. Any number in an answer that no tool produced is flagged for the user to check.

## How it changes the planner's work

Klasora is built for the people who decide where education money goes: planning officers at UBEC, the 37 State Universal Basic Education Boards (SUBEBs), the Federal Ministry of Education, and development partners. It changes their day-to-day work in four ways.

| Planner's task | Without Klasora | With Klasora |
|---|---|---|
| Find where the gaps are | Copy tables out of statistical digests (UBEC publishes PDFs) and survey reports, then reconcile them by hand | One map and ranking for each indicator, with source, year and a quality tag on every figure |
| Decide where teachers and classrooms go | Proportional shares or "biggest need first" rules | An optimiser that puts every classroom where a teacher can staff it, compared side by side with both of those rules. With 13,000 classrooms: 455,000 extra places, against 0 for "biggest need first" |
| Answer a "what if?" from a minister | Send it to an analyst and wait | Change a slider or ask in plain English. A scenario solves in under a second for 37 states, and in about 0.6 s for 774 LGAs |
| Defend the decision | Figures with no trail back to their source | A tool trace for every AI answer, an assumptions register, and data-gap tags |

The AI does the analyst's legwork: it runs scenarios, compares options and explains them. The planner keeps the decision. Every assumption is on a slider, so judgement stays with the person accountable for it.

## Scaling beyond Nigeria

- **The core model needs five numbers per area:** enrolled learners, teachers, classrooms, out-of-school children and school-age population (the data contract is in [`klasora/schema.py`](klasora/schema.py)). Most countries publish the first three in an annual school census (EMIS) and the last two through household surveys such as MICS or DHS.
- **Moving to another country is mostly a data-loading job.** It needs that table, the country's boundaries, and its regional groupings in place of Nigeria's six zones. The optimiser, scores and agent do not change.
- **It also scales down.** The same code already runs on Nigeria's 774 LGAs, so a single SUBEB can plan district by district.
- **The Global Lens already covers 203 countries** from the track datasets. It shows any education ministry where it stands before it plugs in its own census.

> All results are **scenarios under stated assumptions**, not predictions. Every figure in the app carries its source, year and a quality tag: *reported*, *sparse*, *carried forward*, *proxy*, *modelled* or *no data in source*.

---

## Quickstart (5 minutes)

```bash
git clone https://github.com/Ajibson/Klasora.git klasora && cd klasora
python3.12 -m venv .venv && source .venv/bin/activate      # Python 3.12–3.14 tested
pip install -r requirements.txt
streamlit run app/streamlit_app.py                           # opens http://localhost:8501
```

The app runs fully **offline**. Ask Klasora replays eight recorded questions and recomputes every tool output live. To turn on live AI mode:

```bash
cp .env.example .env      # set ANTHROPIC_API_KEY, KLASORA_MODE=auto (optionally KLASORA_LIVE_PASSCODE)
```

**Tests and notebooks**

```bash
pip install -r requirements-dev.txt
pytest                                   # 131 tests: data integrity, optimiser constraints, scores, agent grounding, every page
python scripts/make_notebooks.py         # re-executes notebooks 00–08 from committed data
```

**Deploying** (Streamlit Community Cloud)
1. Create a new app from this repo.
2. Set the main file to `app/streamlit_app.py`.
3. Under Secrets, paste `.streamlit/secrets.toml.example` with your values.

---

## How Klasora answers the track brief

| Brief requirement | Where | Data | Headline metric |
|---|---|---|---|
| Global trends: **access, learning quality, out-of-school, gender parity** | **Global Lens** page; notebook 07 (benchmarks, clusters, global trends) | **The 4 provided datasets**; World Bank classification for peer groups | Peer median and percentile for LAYS, no formal education, net enrolment, gender parity; k-means clusters and nearest peers |
| **(1) Minimise educational resource waste** | **Scenario Planner**, **State drill-down**, **Command Centre** | UBEC 2022 Digest; MICS 2021 | Idle teachers and classrooms put to use; redeployment; waste avoided (₦); Klasora vs naive allocation |
| **(2) Optimise primary-to-secondary retention** | **Retention and Gender** page; Planner *retention target* on junior secondary data | MICS 2021 completion and junior secondary out-of-school; UBEC 2022 JSS tables | Completion 73% → 68% (retention proxy 0.93); retention-risk index; JSS places weighted to high-risk states |
| Gender parity in every ranking | Stress score, retention risk, targeting score, all rankings | UBEC 2022 enrolment by sex; MICS 2021 reading by sex | Girls ÷ boys enrolled; gender gap = \|1 − GPI\| |
| **(3) Where sustainability curricula and reusable materials have the highest SDG 12 impact** | **Sustainability Targeting** page | MICS 2021; UBEC 2022 (ratios, textbooks, enrolment); optional NIHSA 2026 flood | Targeting score 0–100; learners reached; textbooks not newly printed; ₦ and paper avoided; targeted vs spread evenly |
| Learning quality in Nigeria | **Learning Quality** page | MICS 2021 foundational reading and numeracy by state, sex, location and wealth | 28% of children aged 7–14 can read; rural 18% vs urban 38% |
| Decision support | **Ask Klasora** (Claude agent with 9 tools) | All of the above | Tool trace; any answer number not produced by a tool is flagged |

### SDG targets

| Target | What it asks | What Klasora does | Measured by |
|---|---|---|---|
| **12.5** | Waste prevention and reuse | Uses idle classroom seats and surplus teachers before buying new; repairs classrooms in bad condition before replacing them; targets reusable textbooks so later cohorts reuse instead of reprinting. | Idle seats used, teachers redeployed, classrooms repaired, textbooks not reprinted, waste avoided (₦) |
| **12.8** | Education for sustainable development | Pinpoints the states where sustainability curricula and reusable learning kits reach the most at-risk learners, and costs the rollout. | Targeting score 0–100; learners reached; targeted vs spread evenly |
| **12.2** | Efficient use of resources | Reuse cuts paper use; repair keeps buildings already paid for in service. | Tonnes of paper avoided; replacement cost avoided |
| **4.1** | Completion and learning | Plans places for out-of-school children, JSS seats where children drop out after primary, and can prioritise states where the fewest children learn to read. | Places created; retention risk; foundational reading and numeracy |
| **4.5** | Gender parity and equity | Puts the gender gap into every ranking and shows learning by sex, location and wealth. | Girls per boy; reading gaps by group |

SDG 12.8's indicator (12.8.1) tracks education for sustainable development in curricula and teacher education: the
Sustainability Targeting page shows where that rollout reaches the most at-risk learners.

---

## The app

| Page | What it does |
|---|---|
| **Command Centre** | National figures, a stress map (10 layers), a priority insight, and the 5 most underserved states. The stress score includes the gender gap. |
| **Global Lens** | Part 1, global trends: out-of-school children by region since 1990 (stalled since 2015; Sub-Saharan Africa now 40%), gender parity then vs now, learning-adjusted years by income group, secondary enrolment by region. Part 2: a focus country against Sub-Saharan Africa, low income, lower-middle income or the world, with benchmarks, peer distribution, gender and out-of-school trends and clusters. All on the provided datasets. |
| **Learning Quality** | Foundational reading and numeracy (MICS 2021, ages 7–14) by state, sex, urban/rural and wealth; how learning tracks out-of-school rates and crowding; plan with the "learning poverty first" priority. |
| **Retention and Gender** | Retention funnel (proxy), gender gap by zone, retention-risk ranking and map. Links to the retention target in the planner. |
| **Scenario Planner** | Budget and caps; presets: Hope-Edu 13,000 classrooms, staffed, retention target, and repair before build (a reserved budget to repair classrooms in bad condition). Priorities: reach, balanced, equity, learning poverty, retention. Before/after map, impact, save up to 3 scenarios to compare. Primary (state or LGA) and junior secondary data. |
| **Sustainability Targeting** | Targeting score with a "Why this place?" breakdown, rollout assumptions on sliders, waste avoided, and targeted vs spread evenly. |
| **Ask Klasora** | Plain-English questions; the agent calls the optimiser and data tools and shows each call ("How I got this"). |
| **Impact** | Headline results for each objective, and how impact would be measured in a pilot. |
| **Data and Method** | Method, sources and licences, parameters, data-gap register, metric definitions, World Bank context. |
| **State drill-down** | Open from **Select state** in the sidebar: LGA map with school locations, state figures, recommended actions from the optimiser. |

---

## Data

Every source, URL, page or table, vintage and licence is in **[data/SOURCES.md](data/SOURCES.md)**.

**Provided track datasets** (`data/raw/provided/`, unchanged):

| File | Contents | Used for |
|---|---|---|
| `gender_edu_gap.csv` | Net enrolment by sex | Rows before 1990 excluded |
| `out_of_school_children.csv` | Out-of-school counts by sex | Nigeria absent |
| `learning_adjusted_years.csv` | Learning-adjusted years of schooling (LAYS) | Carried-forward values tagged |
| `basic_edu_share.csv` | Share with no formal education | 2015 and 2020 |

All four feed the Global Lens and notebook 07. They also appear outside the Global Lens:
- **Command Centre:** the "Nigeria against its peers" strip shows learning-adjusted years, primary net enrolment, girls per boy and no formal education.
- **Retention and Gender:** the national girls-per-boy trend, Nigeria against the Sub-Saharan aggregate, sits above the state breakdown.
- **Scenario Planner and Impact:** each scenario shows how much of the gap to the Sub-Saharan enrolment median (about 7.0M children) it would close. This is labelled illustrative.
- **Ask Klasora:** the `global_benchmark` tool.

**Nigeria (in-country):**
- **UBEC 2022 Digest of Basic Education Statistics:** 37 states. Tables are transcribed or extracted from the PDF, and every column matches the printed national total.
- **MICS 2021**, via UNICEF Education Fact Sheets 2023: out-of-school, completion, foundational reading and numeracy, by state.
- **UBEC 2022/23 Personnel Audit:** shortage of 194,876. The model reproduces it exactly.
- **GRID3 school locations, HDX boundaries and population:** used for the **modelled** LGA layer in `data/synthetic/`, labelled modelled everywhere.
- **NIHSA 2026 Annual Flood Outlook:** optional sustainability layer.
- **World Bank WDI:** regional context.

### Second country: Tanzania Mainland (region level)

Switch **Country** in the sidebar. Command Centre and the Scenario Planner then run on Tanzania's 26 mainland regions
with Tanzania's own standards (45 pupils per teacher and per classroom) and costs in shillings:

- **BEST 2022 Regional Data** (PO-RALG): government primary schools, enrolment by sex, teachers and classrooms by
  region. Extracted by script; every column sums exactly to the printed Grand Total (10,872,508 pupils, 173,276
  teachers, 141,749 classrooms).
- **DHS 2022** net primary attendance by region: out-of-school = (1 − attendance) × population aged 7–13 (≈2.14M).
  BEST's administrative net enrolment (94.4%) implies fewer; the app says so.
- **HDX COD-PS** population shares and **geoBoundaries** region outlines.
- Unit costs in TSh are labelled assumptions (classroom TSh 25m from district BOOST budget statements; teacher
  TSh 6.5m a year).

Pages that need learning, completion, classroom-condition or flood data stay Nigeria-only and say so. Adding another
country is a data task: a region table in the same format, boundaries, and an entry in `klasora/countries.py`.

### Data gaps: documented, never imputed

| Gap | Handling |
|---|---|
| Nigeria absent from `out_of_school_children` | Shown as *No data in source*; the MICS 2021 figure (8.98M primary-age) appears beside it, labelled external |
| Nigeria's primary net enrolment ends in 2010; no secondary series | Tagged *sparse* / *missing*; in-country analysis uses UBEC 2022 |
| Nigeria's LAYS for 2018 and 2020 are identical (5.04); 19 other countries show the same pattern | Tagged *carried forward* |
| `gender_edu_gap` rows before 1990 (4,482) look modelled | Excluded |
| 61 countries lack at least one clustering feature | Left out of clustering; not imputed |
| No cohort retention data for Nigeria | Completion rates of different cohorts form a labelled **proxy** funnel |
| Enrolment by sex is public-only and gross | Tagged **proxy** |
| LGA teacher, classroom and enrolment figures are not published | Downscaled from state totals; tagged **modelled** |

---

## Assumptions (all on sliders in the app; status shown on the Data and Method page)

| Assumption | Default | Range tested | Basis |
|---|---|---|---|
| Learners per teacher target | 35 | 30–40 | **Sourced:** National Policy on Education 2013, s.20 |
| Learners per classroom target | 35 | 35–50 | **Sourced:** UBE minimum standard |
| Cost per classroom | ₦8.3M | ₦3.4–15M | Assumption anchored on a reported UBEC 2023 budget average; no official unit cost |
| Annual cost per teacher | ₦1.5M | ₦0.84–2.5M | Assumption; low end = statutory minimum wage (₦70,000/month, 2024) |
| **Cost to repair a classroom in bad condition** | **₦3.0M** | ₦1.5–5M | Assumption (about a third of new build); no official rehabilitation cost found |
| Years of salary counted | 3 | 1–5 | Assumption |
| Enrolment uptake per place created | 0.7 | 0.5–0.9 | Assumption; expected enrolment is always shown as a range |
| **Textbooks per learner** | **3** | 1–6 | Assumption |
| **Reuse cycles per textbook** | **3** | 1–6 | Assumption |
| **Cost per textbook** | **₦1,500** | ₦800–3,000 | Assumption; no official price obtainable |
| **Paper per textbook** | **0.25 kg** | 0.15–0.4 | Assumption |
| **Sustainability curriculum kit** (class set of reusable readers + teacher guide) | ₦200,000 per class | ₦120,000–350,000 | Assumption |
| **Teacher training for the curriculum** | ₦50,000 per teacher | ₦20,000–150,000 | Assumption; SDG indicator 12.8.1 tracks teacher education |
| Learners per kit / years a kit is used | 40 / 4 | 35–50 / 3–5 | Assumption (UBE class-size standard is 35) |
| Curriculum budget | ₦0.5B | ₦0–5B | Policy input |
| Sustainability rollout budget | ₦1.5B | ₦0.5–10B | Policy input |
| Targeted states / coverage ceiling | top 10 / 50% of enrolment | 3–37 | Policy rule |
| Policy weights: quality, equity, learning, retention, sustainability components | see app | 0–2 | Policy choices, not data |

**Waste-avoided formulas**

- **Reusable materials:**
  - textbooks not newly printed = learners × textbooks per learner × (reuse cycles − 1)
  - ₦ avoided = textbooks not printed × cost per textbook
  - paper avoided = textbooks not printed × kg per textbook ÷ 1,000
- **Teachers and classrooms:** redeployed teachers × (years × annual cost − redeployment cost) + idle classroom seats used ÷ 35 × cost per classroom.
- **Sustainability curriculum:** classes equipped = curriculum budget ÷ (kit cost + training cost per teacher); one teacher trained per class; learner-years = classes × learners per kit × years in use; readers not reprinted = learners per year × (years in use − 1).
- **Repair before build:** replacement cost avoided = classrooms repaired × (cost per classroom − repair cost). UBEC 2022 records 195,183 of 408,194 public primary classrooms in bad condition. Repairs come from a reserved budget and make pupils already in those rooms safer; they add no new places.

---

## Method in brief

- **Gap model.** For each state or LGA it computes teachers needed for current learners at 1:35, teachers and classrooms above the norm (idle capacity), and gaps if every out-of-school child enrolled.
- **Optimiser.** A mixed-integer linear programme (SciPy, HiGHS) chooses new teachers, new classrooms and within-state redeployment.
  - **Objective:** maximise places for out-of-school children plus, with weights, learners brought to the 35:1 norm.
  - **Constraint:** every place needs a classroom seat *and* a teacher.
  - **Optional weights:** low access, learning poverty and retention risk.
  - **Comparison:** results are compared with proportional and "biggest need first" allocation using the same resources.
- **Scores** (`klasora/model/scores.py`). Each is the average percentile rank across the 37 states of named inputs; nothing is hidden.
  - **Stress:** learners per teacher, learners per classroom, out-of-school rate and gender gap.
  - **Retention risk:** completion drop, junior secondary out-of-school rate, gender gap, out-of-school density and learners per teacher.
  - **Sustainability targeting:** dropout risk, resource pressure, learner volume and optional flood exposure.
- **Global Lens.**
  - Peer medians and interquartile ranges.
  - k-means clustering (k chosen by silhouette score) on standardised learning-adjusted years, no formal education, primary net enrolment and primary gender parity.
  - **No other modelling on the sparse global files.**
- **Validation.**
  - The national gap reproduces UBEC's 194,876.
  - Totals match printed tables.
  - Every optimiser constraint is tested.
  - Sensitivity runs: Klasora beats naive allocation in all 18.
  - Every recorded AI answer is re-checked so that no number lacks a tool source.

## Repository

```
app/                 Streamlit app (router + views/ + components/)
klasora/             Python package: data contract, gap model, optimiser, scores, global_lens, sustainability, agent
data/raw/provided/   the 4 provided track datasets (unchanged)
data/raw/manual/     hand-transcribed / extracted source tables (each row cites its page)
data/processed/      clean tables the app reads
data/synthetic/      MODELLED LGA layer (labelled)
data/demo_cache/     recorded agent sessions for offline mode
notebooks/           00–08: global context, cleaning, EDA, gap model, optimiser validation, sensitivity,
                     retention/gender/sustainability, Global Lens + global trends on the provided datasets,
                     repair before build / learning quality / curriculum / Tanzania
scripts/             build, extract, record and notebook scripts
docs/                impact assessment, project documentation
design/stitch/       the Stitch design system and screen mock-ups the UI follows (reference only)
tests/               pytest suite
```

## Limitations

- **Model scope:** single-period with linear costs. It does not model insecurity, travel time or individual schools.
- **LGA figures** are modelled. **Retention** uses proxies. **Unit costs and textbook figures** are assumptions with tested ranges.
- **Global comparisons** use the latest year available per country, and the year is always shown.

## Licence

MIT. Data sources keep their own licences; see `data/SOURCES.md`.
