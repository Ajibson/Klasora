# Notebooks

All notebooks run top to bottom from committed data and are saved **with outputs**, so they can be read on GitHub
without running anything. To regenerate and re-execute them:

```bash
pip install -r requirements-dev.txt
python scripts/make_notebooks.py
```

| Notebook | What it covers |
|----------|----------------|
| [01_data_cleaning](01_data_cleaning.ipynb) | Transcribed source tables → `state_master.csv`; integrity checks (sums equal printed national totals; OOS vs MICS; data-quality flags); the modelled LGA layer and its checks |
| [02_eda](02_eda.ipynb) | Learners per teacher by state, where out-of-school children are, zone shares, OOS rate vs crowding, within-state (LGA, modelled) spread |
| [03_gap_model](03_gap_model.ipynb) | Teacher and classroom gaps; **exact reconciliation with UBEC's 194,876 shortage**; surplus/deficit maldistribution; sensitivity to the norm |
| [04_optimiser_validation](04_optimiser_validation.ipynb) | Constraint checks, solve times, Klasora vs naive allocations with equal resources, redeployment flows, determinism |
| [05_sensitivity](05_sensitivity.ipynb) | One-at-a-time sweeps over cost, uptake, horizon, norm and policy weight; robustness of Klasora's advantage |

The analysis code lives in the `klasora` package, so the notebooks, the app and the AI agent all compute numbers the
same way.
