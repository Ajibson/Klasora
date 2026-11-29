# Notebooks

All notebooks run top to bottom from committed data and are saved **with outputs**, so they can be read on GitHub
without running anything. To regenerate and re-execute them:

```bash
pip install -r requirements-dev.txt
python scripts/make_notebooks.py
```

| Notebook | What it covers |
|----------|----------------|
| [00_global_context](00_global_context.ipynb) | World Bank trends (World, Sub-Saharan Africa, South Asia, lower-middle income): completion, learning poverty, gender parity; why Nigeria and why primary-to-secondary |
| [01_data_cleaning](01_data_cleaning.ipynb) | Transcribed source tables → `state_master.csv`; integrity checks (sums equal printed national totals; OOS vs MICS; data-quality flags); the modelled LGA layer and its checks |
| [02_eda](02_eda.ipynb) | Learners per teacher by state, where out-of-school children are, zone shares, OOS rate vs crowding, within-state (LGA, modelled) spread |
| [03_gap_model](03_gap_model.ipynb) | Teacher and classroom gaps; **exact reconciliation with UBEC's 194,876 shortage**; surplus/deficit maldistribution; sensitivity to the norm |
| [04_optimiser_validation](04_optimiser_validation.ipynb) | Constraint checks, solve times, Klasora vs naive allocations with equal resources, redeployment flows, determinism |
| [05_sensitivity](05_sensitivity.ipynb) | One-at-a-time sweeps over cost, uptake, horizon, norm and policy weight; robustness of Klasora's advantage |
| [07_global_lens_provided_datasets](07_global_lens_provided_datasets.ipynb) | **The four provided track datasets:** ingest checks, Nigeria data-gap register, peer benchmarks, k-means clustering (silhouette-chosen k), nearest peers, and **global trends** (out-of-school by region since 1990, gender parity then vs now, secondary enrolment by region) |
| [06_retention_gender_learning_sustainability](06_retention_gender_learning_sustainability.ipynb) | Primary-to-JSS completion drop, JSS out-of-school, gender parity, foundational learning, and sustainability-learning targeting |
| [08_repair_learning_curriculum_tanzania](08_repair_learning_curriculum_tanzania.ipynb) | **Repair before build** (classrooms in bad condition, repair vs replace, reserved repair budget); **learning quality** by sex, location and wealth; the **sustainability curriculum** beside reusable textbooks; **Tanzania Mainland** (BEST 2022 checks, gaps at 1:45, optimiser vs naive) |

The analysis code lives in the `klasora` package, so the notebooks, the app and the AI agent all compute numbers the
same way.
