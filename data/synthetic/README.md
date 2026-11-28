# Modelled data (LGA layer)

**Everything in this folder is MODELLED, not published.** Nigeria publishes public primary teacher, classroom,
enrolment and out-of-school figures at **state** level. To illustrate LGA-level planning, Klasora downscales each
state's published totals to its 774 LGAs using simple, documented rules. The app, README and deck label every LGA
figure as modelled.

| File | What it is |
|------|------------|
| `synthetic_lga_master.csv` | 774 LGAs in the `klasora.schema` contract; `is_modelled=True`; every `*_source` starts with `modelled:` |
| `synthetic_lga_checks.json` | Build checks: state totals preserved exactly, coverage, distribution summaries |

Built by [`scripts/build_lga.py`](../../scripts/build_lga.py) from:

- State totals: `data/processed/state_master.csv` (UBEC 2022 Digest; MICS 2021 OOS rates)
- LGA polygons: HDX COD-AB Nigeria admin 2 (`adm2_pcode`), CC BY-IGO
- LGA population by age band: HDX COD-PS Nigeria 2020, CC BY-IGO
- Public primary school locations: GRID3 Nigeria schools, CC BY

## Rules

| Field | Rule | Why |
|-------|------|-----|
| Primary-age population (6–11) | 0.8 × age 5–9 + 0.4 × age 10–14 (uniform within band), scaled to the state total | Age bands are 5-yearly |
| Teachers, classrooms | State total × LGA share of the state's GRID3 public primary schools | Staff and rooms follow schools |
| Enrolled learners | State total × (0.5 × school share + 0.5 × child-population share) | Pupils follow both where schools are and where children live |
| Out-of-school children | State total × child-pop share, weighted up where schools per child are below the state average | Fewer schools per child → more children out of school |
| Access score | Schools per 1,000 children aged 6–11, scaled 0–1 nationally (98th percentile capped) | Proxy for physical access |

Totals are allocated with largest-remainder rounding, so every LGA column sums **exactly** to its state total
(asserted in `tests/test_data_layers.py`).

## Known limitations

- GRID3 student and teacher counts were not used: they cover only ~5% of public primary schools and contain errors.
- The allocation rules create within-state variation from school density; real staffing may differ.
- Redeployment results at LGA level are therefore **illustrative of the method**, not a staffing plan.
