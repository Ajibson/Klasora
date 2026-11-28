"""Generate and execute the analysis notebooks in notebooks/ (outputs saved so they read on GitHub).

Usage:  python scripts/make_notebooks.py          # build + execute all
Every notebook runs top to bottom from committed data (data/raw/manual, data/processed, data/synthetic).
"""

from __future__ import annotations

import sys
from pathlib import Path

import nbformat as nbf
from nbconvert.preprocessors import ExecutePreprocessor

ROOT = Path(__file__).resolve().parent.parent
NB_DIR = ROOT / "notebooks"

SETUP = '''import sys, json, time
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from klasora.config import PARAMS, with_overrides
from klasora.data import load_units
from klasora.model.gaps import compute_gaps, national_summary

pd.set_option("display.float_format", lambda x: f"{x:,.2f}")
pd.set_option("display.max_columns", 30)
BLUE, RED, GRAY, INK = "#2370cd", "#d0453b", "#9aa3ad", "#1F2A37"   # one hue for magnitude; blue/red diverging
plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": GRAY, "axes.grid": True, "grid.color": "#E6E0D4", "grid.linewidth": 0.6,
                     "axes.axisbelow": True, "font.size": 9, "axes.titleweight": "bold"})'''


def md(s):
    return nbf.v4.new_markdown_cell(s.strip())


def code(s):
    return nbf.v4.new_code_cell(s.strip())


NOTEBOOKS = {}

# ---------------------------------------------------------------------------------------------
NOTEBOOKS["01_data_cleaning.ipynb"] = [
    md("""
# 01 · Data cleaning and the processed tables

**Klasora** · Team Future Imagined · 10Analytics Global Hackathon 2026

This notebook rebuilds the two tables the app uses and shows every integrity check.

| Layer | File | Status |
|---|---|---|
| State (37) | `data/processed/state_master.csv` | **Published** figures (UBEC 2022 Digest; MICS 2021 rates) plus documented calculations |
| LGA (774) | `data/synthetic/synthetic_lga_master.csv` | **Modelled** downscaling of state totals (see `data/synthetic/README.md`) |

Every source, URL, page and vintage is listed in `data/SOURCES.md`.
"""),
    code(SETUP),
    md("## 1. Hand-transcribed source tables\nTranscribed from the PDFs page by page (page/table references are kept in each row)."),
    code('''MANUAL = ROOT / "data/raw/manual"
ubec = pd.read_csv(MANUAL / "ubec_digest_2022_state_public_primary.csv")
mics = pd.read_csv(MANUAL / "mics2021_state_primary_oos_rate.csv")
print(ubec.shape, mics.shape)
ubec.drop(columns=["page_or_table"]).head(8)'''),
    code('''mics[["state", "primary_oos_rate_pct", "vintage"]].head(8)'''),
    md("## 2. Build the state table and check it\n`out-of-school = MICS 2021 primary OOS rate × UBEC 2022 population aged 6–11` (a derived figure, labelled as such)."),
    code('''sys.path.insert(0, str(ROOT / "scripts"))
import build_processed
state, checks = build_processed.build()
pd.Series({k: v for k, v in checks.items() if not isinstance(v, (list, dict))})'''),
    code('''print("Columns sum exactly to the national row printed in the Digest:", checks["sum_matches_printed_national"])
print("States with enrolment above their 6-11 population:", checks["data_quality_flags"])'''),
    md("""
**Reading the checks**

* Every state column adds up **exactly** to the national total printed in the UBEC 2022 Digest.
* The derived out-of-school total (8.78M) is within 2.2% of the 8.98M published by UNICEF/MICS. The gap comes from rates printed as whole percentages and a 2021 vs 2022 population base.
* The model's national teacher gap at the 1:35 policy norm reproduces **UBEC's published shortage of 194,876 exactly**. See notebook 03.
* Some states report public primary enrolment above their 6–11 population, which is likely over-age pupils. They are flagged, not altered.
"""),
    code('''state.loc[state["data_quality_flag"] != "", ["unit_name", "learners", "primary_age_pop", "data_quality_flag"]]'''),
    md("## 3. The modelled LGA layer\nRebuilt from the large raw files when they are present (see `scripts/fetch_data.py`); otherwise the committed output and its checks are loaded."),
    code('''raw_needed = [ROOT / "data/raw/hdx_cod_ab_nga/extracted/nga_admin2.geojson",
              ROOT / "data/raw/grid3_nga_education_facilities/Nigeria_Schools_points.csv"]
if all(p.exists() for p in raw_needed):
    import build_lga
    lga, _geo, lga_checks, _schools = build_lga.build()
    print("rebuilt from raw files")
else:
    lga = load_units("lga")
    lga_checks = json.loads((ROOT / "data/synthetic/synthetic_lga_checks.json").read_text())
    print("raw files not present: loaded committed output")
lga_checks'''),
    code('''from klasora.schema import validate_units
s, l = validate_units(load_units("state")), validate_units(load_units("lga"))
print(f"state: {len(s)} rows, modelled rows: {int(s.is_modelled.sum())}")
print(f"lga:   {len(l)} rows, modelled rows: {int(l.is_modelled.sum())}")
cols = ["learners", "teachers", "classrooms", "oos", "primary_age_pop"]
diff = (l.groupby("state_name")[cols].sum() - s.set_index("state_name")[cols]).abs().to_numpy().max()
print("max |LGA sum - state total| across all columns:", diff)'''),
]

# ---------------------------------------------------------------------------------------------
NOTEBOOKS["02_eda.ipynb"] = [
    md("""
# 02 · Exploratory analysis

The scale and the geography of the problem in Nigeria's public primary schools: where the out-of-school children
are, how crowded classrooms are, and where teachers are short or in surplus.
"""),
    code(SETUP),
    code('''s = compute_gaps(load_units("state"), PARAMS)
pd.Series(national_summary(s)).to_frame("national (public primary, 2022)")'''),
    md("## Learners per teacher by state\nDashed line: the National Policy on Education norm of 35."),
    code('''d = s.sort_values("ltr")
fig, ax = plt.subplots(figsize=(7, 7))
ax.barh(d["unit_name"], d["ltr"], color=BLUE, height=0.6)
ax.axvline(PARAMS["target_ltr"].value, color=INK, ls="--", lw=1)
ax.set_xlabel("Learners per teacher (public primary, UBEC 2022)")
ax.set_title("Learners per teacher, by state")
plt.tight_layout(); plt.show()'''),
    md("## Where are the out-of-school children?"),
    code('''d = s.sort_values("oos", ascending=False).head(15).iloc[::-1]
fig, ax = plt.subplots(figsize=(7, 4.5))
ax.barh(d["unit_name"], d["oos"] / 1e3, color=BLUE, height=0.6)
ax.set_xlabel("Primary-age out-of-school children (thousands; MICS 2021 rate × 2022 population)")
ax.set_title("Top 15 states by out-of-school children")
plt.tight_layout(); plt.show()'''),
    code('''z = s.groupby("zone")[["oos", "learners", "teachers", "primary_age_pop"]].sum()
z["share_of_national_oos"] = z["oos"] / z["oos"].sum()
z["learners_per_teacher"] = z["learners"] / z["teachers"]
z.sort_values("oos", ascending=False)'''),
    md("""
By this derivation the North-West and North-East together hold most primary-age out-of-school children (see
`share_of_national_oos`). That is higher than UNICEF's often-quoted "two-thirds in the North-East and North-West",
which is based on a different data year and age band. These shares are **our calculation** from MICS 2021 rates
× 2022 population, not a published figure.
"""),
    md("## Out-of-school rate vs. crowding\nStates where many children are out of school also tend to have the most crowded classrooms, so adding places there needs teachers as well as rooms."),
    code('''fig, ax = plt.subplots(figsize=(6.5, 4.5))
ax.scatter(s["ltr"], s["oos_rate"] * 100, s=28, color=BLUE, edgecolor="white", linewidth=0.8)
for _, r in s.nlargest(6, "oos_rate").iterrows():
    ax.annotate(r["unit_name"], (r["ltr"], r["oos_rate"] * 100), fontsize=7, xytext=(4, 2), textcoords="offset points")
ax.axvline(35, color=INK, ls="--", lw=1)
ax.set_xlabel("Learners per teacher"); ax.set_ylabel("Primary out-of-school rate, % (MICS 2021)")
ax.set_title("Out-of-school rate vs learners per teacher, by state")
plt.tight_layout(); plt.show()
print("Spearman correlation:", round(s["ltr"].corr(s["oos_rate"], method="spearman"), 2))'''),
    md("## Within-state variation (modelled LGA layer)\nLGA figures are **modelled** from state totals; the spread illustrates why state averages hide local need."),
    code('''l = compute_gaps(load_units("lga"), PARAMS)
fig, ax = plt.subplots(figsize=(7, 3.5))
ax.hist(l["ltr"].clip(upper=200).dropna(), bins=50, color=BLUE, edgecolor="white", linewidth=0.4)
ax.axvline(35, color=INK, ls="--", lw=1)
ax.set_xlabel("Learners per teacher (modelled LGA, capped at 200 for display)"); ax.set_ylabel("LGAs")
ax.set_title("Distribution of learners per teacher across 774 LGAs (modelled)")
plt.tight_layout(); plt.show()
l["ltr"].describe(percentiles=[.05, .25, .5, .75, .95])'''),
]

# ---------------------------------------------------------------------------------------------
NOTEBOOKS["03_gap_model.ipynb"] = [
    md("""
# 03 · Gap model and reconciliation with UBEC

For each unit *i* (target ratio τ = 35 learners per teacher, NPE 2013 s.20):

* **Overcrowding gap** `E_i = max(0, L_i/τ − T_i)`: teachers needed to bring current learners to the norm
* **Teacher surplus** `S_i = max(0, T_i − L_i/τ)`: teachers above what current learners need
* **Classroom surplus** `max(0, C_i − L_i/35)` (UBE minimum standard of 35 per classroom)
"""),
    code(SETUP),
    code('''s = compute_gaps(load_units("state"), PARAMS)
tau = PARAMS["target_ltr"].value
net = s["learners"].sum() / tau - s["teachers"].sum()
recon = pd.Series({
    "Teachers required at 1:35 (Σ learners / 35)": s["learners"].sum() / tau,
    "Teachers available (UBEC 2022)": s["teachers"].sum(),
    "National net shortage (model)": net,
    "UBEC published shortage": 194_876,
    "Sum of state-level deficits": s["overcrowding_teacher_gap"].sum(),
    "Sum of state-level surpluses": s["teacher_surplus"].sum(),
    "States with a surplus": int((s["teacher_surplus"] > 0).sum()),
}).round(0)
assert round(net) == 194_876
recon.to_frame("teachers")'''),
    md("""
**Finding: the national shortage hides a maldistribution.** At the 1:35 norm, the model reproduces UBEC's
194,876 national shortage exactly. But that figure nets surpluses against deficits. Summed state by state, short-staffed
states need about **251,600** teachers, while **18 states hold about 56,700 teachers above the norm**. Hiring alone
does not fix this. Placement and redeployment matter, which is the problem Klasora addresses.
"""),
    code('''d = s.assign(balance=s["teacher_surplus"] - s["overcrowding_teacher_gap"]).sort_values("balance")
fig, ax = plt.subplots(figsize=(7, 7))
ax.barh(d["unit_name"], d["balance"] / 1e3, color=np.where(d["balance"] < 0, RED, BLUE), height=0.6)
ax.axvline(0, color=INK, lw=0.8)
ax.set_xlabel("Teachers above (+) or below (−) the 1:35 norm, thousands")
ax.set_title("Teacher surplus and deficit by state (public primary, 2022)")
plt.tight_layout(); plt.show()'''),
    md("## How sensitive is the gap to the norm?"),
    code('''rows = []
for t in [30, 35, 40, 45]:
    g = compute_gaps(load_units("state"), with_overrides({"target_ltr": t}))
    rows.append({"target learners/teacher": t, "national net shortage": g["learners"].sum() / t - g["teachers"].sum(),
                 "sum of state deficits": g["overcrowding_teacher_gap"].sum(),
                 "sum of state surpluses": g["teacher_surplus"].sum(),
                 "states in surplus": int((g["teacher_surplus"] > 0).sum())})
pd.DataFrame(rows).set_index("target learners/teacher").round(0)'''),
    md("## Classrooms"),
    code('''c = pd.Series({
    "Classrooms (UBEC 2022)": s["classrooms"].sum(),
    "  of which in bad condition": s["classrooms_bad"].sum(),
    "Learners per classroom (national)": s["learners"].sum() / s["classrooms"].sum(),
    "Classrooms needed at 35/classroom for current learners": s["learners"].sum() / 35,
    "Sum of state classroom surpluses (idle rooms at the norm)": s["classroom_surplus"].sum(),
    "Classrooms needed if all OOS children enrolled (Σ states)": s["classroom_gap_full"].sum(),
}).round(1)
c.to_frame("value")'''),
    md("Nearly half the existing classrooms are reported to be in bad condition (UBEC 2022, Table 3.2). Rehabilitation is a natural extension of Klasora. It is not modelled in this prototype."),
]

# ---------------------------------------------------------------------------------------------
NOTEBOOKS["04_optimiser_validation.ipynb"] = [
    md("""
# 04 · Optimiser validation

The Klasora MILP (`klasora/optimiser/lp.py`, solved with HiGHS via scipy) decides new teachers, new classrooms,
within-state redeployment, places for out-of-school children and overcrowding relief per unit, under a budget and
policy caps. Here we check that:

1. every constraint holds in the returned solution,
2. it beats naive allocations given the **same** teachers and classrooms,
3. results are stable and fast enough for an interactive app.
"""),
    code(SETUP),
    code('''from klasora.optimiser.scenarios import ScenarioInput, run_scenario, baseline_comparison

def check_constraints(res):
    a, p = res.allocation, {k: v.value for k, v in res.params.items()}
    ok = {
        "places <= out-of-school": (a.places <= a.oos + 1e-6).all(),
        "places <= classroom seats": (a.places <= p["target_lcr"] * (a.new_classrooms + a.classroom_surplus) + 1e-6).all(),
        "teacher balance": (a.places / p["target_ltr"] + a.overcrowding_teachers_used
                             <= a.new_teachers + a.net_redeployed + a.teacher_surplus + 1e-6).all(),
        "budget": res.metrics["cost_total"] <= res.inputs.budget_ngn_million + 1e-6,
        "redeployment nets to zero": abs(a.net_redeployed.sum()) < 1e-6,
    }
    if res.inputs.max_classrooms is not None:
        ok["classroom cap"] = res.metrics["new_classrooms"] <= res.inputs.max_classrooms
    if res.inputs.max_new_teachers is not None:
        ok["teacher cap"] = res.metrics["new_teachers"] <= res.inputs.max_new_teachers
    return ok

SCENARIOS = {
    "A. Hope-Edu 13,000 classrooms, no new teachers (state)":
        ScenarioInput("state", 107_900, 13_000, 0, commit_classrooms=True),
    "B. 13,000 classrooms + up to 194,876 teachers, ₦500bn (state)":
        ScenarioInput("state", 500_000, 13_000, 194_876, commit_classrooms=True),
    "C. A + within-state redeployment (LGA, modelled)":
        ScenarioInput("lga", 120_000, 13_000, 0, redeploy=True, commit_classrooms=True),
}
results, rows = {}, []
for name, inp in SCENARIOS.items():
    t0 = time.time(); r = run_scenario(inp); dt = time.time() - t0
    results[name] = r
    ok = check_constraints(r)
    m = r.metrics
    rows.append({"scenario": name, "solve_s": round(dt, 2), "status": r.solver_status,
                 "mip_gap": r.mip_gap, "all_constraints_hold": all(ok.values()),
                 "places": m["places_created"], "learners_to_target": m["learners_to_target"],
                 "new_teachers": m["new_teachers"], "teachers_redeployed": m["teachers_redeployed"],
                 "cost_bn": m["cost_total"] / 1e3})
pd.DataFrame(rows).set_index("scenario")'''),
    md("## Klasora vs naive allocations (same new teachers and classrooms)\nThe *No new resources* row is what existing spare capacity could absorb anyway; it is the floor every strategy shares."),
    code('''for name, r in results.items():
    print(name)
    display(baseline_comparison(r)[["strategy", "places_created", "learners_to_target", "ltr_after"]].round(1))'''),
    code('''cmp = baseline_comparison(results["A. Hope-Edu 13,000 classrooms, no new teachers (state)"]).iloc[::-1]
fig, ax = plt.subplots(figsize=(7, 2.8))
ax.barh(cmp["strategy"], cmp["places_created"] / 1e3, color=[GRAY, GRAY, GRAY, BLUE], height=0.55)
for y, v in enumerate(cmp["places_created"] / 1e3):
    ax.text(v + 8, y, f"{v:,.0f}k", va="center", fontsize=8, color=INK)
ax.set_xlabel("Places for out-of-school children (thousands)")
ax.set_title("Where 13,000 classrooms go matters (no new teachers)")
plt.tight_layout(); plt.show()'''),
    md("""
**Reading scenario A.** Existing spare teachers and classrooms could absorb about 502k out-of-school children with no
new spending. Klasora places the 13,000 classrooms where teachers are available, so all 455,000 new seats are filled
(13,000 × 35). "Biggest need first" puts them where there are no teachers to staff them and adds nothing above the
floor.
"""),
    md("## Where the classrooms go in scenario A"),
    code('''a = results["A. Hope-Edu 13,000 classrooms, no new teachers (state)"].allocation
a[a.new_classrooms > 0].sort_values("new_classrooms", ascending=False)[
    ["unit_name", "new_classrooms", "places", "teacher_surplus", "ltr_before", "ltr_after"]].round(1)'''),
    md("## Redeployment flows (scenario C, modelled LGA data, illustrative)"),
    code('''r = results["C. A + within-state redeployment (LGA, modelled)"]
names = r.allocation.set_index("unit_id")[["unit_name", "state_name", "ltr_before"]]
f = r.flows.sort_values("teachers", ascending=False).head(10)
f.assign(from_lga=f.from_unit.map(names.unit_name), to_lga=f.to_unit.map(names.unit_name),
         state=f.from_unit.map(names.state_name), from_ltr=f.from_unit.map(names.ltr_before),
         to_ltr=f.to_unit.map(names.ltr_before))[["state", "from_lga", "from_ltr", "to_lga", "to_ltr", "teachers"]].round(1)'''),
    md("## Determinism\nThe same inputs give the same scenario ID and the same allocation, which is what makes offline replay of the agent verifiable."),
    code('''from klasora.optimiser import scenarios as sc
inp = SCENARIOS["B. 13,000 classrooms + up to 194,876 teachers, ₦500bn (state)"]
sc._REGISTRY.clear(); r1 = run_scenario(inp)
sc._REGISTRY.clear(); r2 = run_scenario(inp)
print(r1.scenario_id == r2.scenario_id, r1.allocation[["new_teachers", "new_classrooms"]].equals(r2.allocation[["new_teachers", "new_classrooms"]]))'''),
]

# ---------------------------------------------------------------------------------------------
NOTEBOOKS["05_sensitivity.ipynb"] = [
    md("""
# 05 · Sensitivity analysis

Unit costs and enrolment uptake are **assumptions** (no official classroom unit cost or salary scale was obtainable;
see `data/SOURCES.md`). This notebook varies each assumption one at a time across its low/base/high range and asks:

1. How much do the headline numbers move?
2. Does Klasora's advantage over naive allocation survive?
"""),
    code(SETUP),
    code('''from klasora.optimiser.scenarios import ScenarioInput, run_scenario, baseline_comparison

def run(base_kwargs, overrides):
    """Run a scenario and score Klasora against naive strategies on the objective it optimises:
    weighted impact = places for out-of-school children + quality_weight × learners brought to the target ratio."""
    r = run_scenario(ScenarioInput(**base_kwargs, overrides=overrides))
    mu = r.params["quality_weight"].value
    cmp = baseline_comparison(r).set_index("strategy")
    cmp["weighted_impact"] = cmp["places_created"] + mu * cmp["learners_to_target"]
    naive = cmp.drop(index=["Klasora (optimised)", "No new resources (existing spare capacity only)"])
    m = r.metrics
    return {"places": m["places_created"], "expected_enrolment": m["expected_enrolment"]["base"],
            "learners_to_target": m["learners_to_target"], "new_teachers": m["new_teachers"],
            "new_classrooms": m["new_classrooms"], "cost_per_place_m": m["cost_per_place"],
            "advantage_weighted_impact": cmp.loc["Klasora (optimised)", "weighted_impact"] - naive["weighted_impact"].max(),
            "advantage_places": m["places_created"] - naive["places_created"].max()}

# Budget-limited scenario: ₦500bn, no classroom/teacher caps, so cost assumptions genuinely bind.
B = dict(level="state", budget_ngn_million=500_000)
SWEEP = {k: [PARAMS[k].low, PARAMS[k].value, PARAMS[k].high]
         for k in ["cost_classroom", "cost_teacher_year", "uptake", "horizon_years", "target_ltr"]}
SWEEP["quality_weight"] = [0.0, 0.5, 1.0]
rows = []
for k, vals in SWEEP.items():
    for v in vals:
        rows.append({"parameter": k, "value": v, "is_base": v == PARAMS[k].value, **run(B, {k: v} if v != PARAMS[k].value else {})})
sens = pd.DataFrame(rows)
sens.round(1)'''),
    md("## Range of places created under each assumption (₦500bn, no caps)"),
    code('''base = sens[sens.is_base].iloc[0]["places"]
rng = sens.groupby("parameter")["places"].agg(["min", "max"])
rng = rng.assign(span=rng["max"] - rng["min"]).sort_values("span")
fig, ax = plt.subplots(figsize=(7, 3))
ax.barh(rng.index, (rng["max"] - rng["min"]) / 1e3, left=rng["min"] / 1e3, color=BLUE, height=0.5)
ax.axvline(base / 1e3, color=INK, ls="--", lw=1)
ax.set_xlabel("Places for out-of-school children (thousands), low–high of each assumption")
ax.set_title("Which assumptions move the result most?")
plt.tight_layout(); plt.show()'''),
    md("""
## Does the advantage over naive allocation survive?

The fair yardstick is the quantity Klasora optimises: **weighted impact** = places + quality weight × learners brought
to the target ratio. Each naive strategy gets the same numbers of new teachers and classrooms. On *places alone*
Klasora can fall slightly behind when the quality weight is high, because it deliberately trades a few places for
much larger overcrowding relief. Both are shown.
"""),
    code('''adv = sens[["parameter", "value", "advantage_weighted_impact", "advantage_places"]]
print(f'Min advantage in weighted impact across all runs: {adv["advantage_weighted_impact"].min():,.0f}')
print(f'Min advantage in places alone across all runs:    {adv["advantage_places"].min():,.0f}')
adv.round({"advantage_weighted_impact": 0, "advantage_places": 0})'''),
    md("## Scenario A (classrooms only) across classroom cost and uptake"),
    code('''A = dict(level="state", budget_ngn_million=300_000, max_classrooms=13_000, max_new_teachers=0, commit_classrooms=True)
rows = []
for cc in [PARAMS["cost_classroom"].low, PARAMS["cost_classroom"].value, PARAMS["cost_classroom"].high]:
    for up in [PARAMS["uptake"].low, PARAMS["uptake"].value, PARAMS["uptake"].high]:
        rows.append({"cost_classroom_m": cc, "uptake": up, **run(A, {"cost_classroom": cc, "uptake": up})})
pd.DataFrame(rows).round(1)'''),
    md("## Conclusions (computed from the runs above)"),
    code('''base_row = sens[sens.is_base].iloc[0]
spans = sens.groupby("parameter")["places"].agg(lambda s: s.max() - s.min()).sort_values(ascending=False)
print(f"Base case (₦500bn, no caps): {base_row.places:,.0f} places, {base_row.learners_to_target:,.0f} learners to target ratio,"
      f" {base_row.new_teachers:,.0f} teachers, {base_row.new_classrooms:,.0f} classrooms.")
print("Assumptions ranked by how much they move places created:")
for k, v in spans.items():
    print(f"  {k:<18} range {v:,.0f} places")
print(f"Klasora's weighted-impact advantage over the best naive strategy is >= 0 in every run: "
      f"{bool((sens.advantage_weighted_impact >= -1e-6).all())} (min {sens.advantage_weighted_impact.min():,.0f}).")
print("Expected enrolment = places x uptake, so it is always reported as a low/base/high range.")'''),
]


def main():
    NB_DIR.mkdir(exist_ok=True)
    for name, cells in NOTEBOOKS.items():
        nb = nbf.v4.new_notebook()
        nb["cells"] = cells
        nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        ExecutePreprocessor(timeout=600, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(NB_DIR)}})
        nbf.write(nb, NB_DIR / name)
        print("executed", name)


if __name__ == "__main__":
    sys.exit(main())
