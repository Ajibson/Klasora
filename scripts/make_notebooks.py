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

**Klasora** · Team Future Imagined · 10Alytics Global Hackathon 2026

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


NOTEBOOKS["00_global_context.ipynb"] = [
    md("""
# 00 · Global context: why Nigeria, why primary-to-secondary

The track asks us to analyse global trends in basic education access, learning quality, out-of-school populations
and gender parity. This notebook uses World Bank WDI aggregates (CC BY 4.0; `data/processed/global_wdi.csv`, built by
`scripts/build_global.py`) for the world, Sub-Saharan Africa, South Asia and lower-middle-income countries.
Nigeria's own WDI completion series stops in 2010, so Nigeria figures come from MICS 2021 (household survey,
UNICEF fact sheets 2023) and are **not strictly comparable** with the WDI series.
"""),
    code(SETUP),
    code('''w = pd.read_csv(ROOT / "data/processed/global_wdi.csv")
AREAS = ["World", "South Asia", "Lower-middle income", "Sub-Saharan Africa"]
COL = {"World": INK, "South Asia": "#1ba7a0", "Lower-middle income": "#7c6fd6", "Sub-Saharan Africa": "#e8a33d"}
latest = (w[w.area.isin(AREAS)].sort_values("year").groupby(["indicator", "area"]).tail(1)
          .pivot(index="area", columns="indicator", values="value").round(1))
latest'''),
    md("## Completion falls sharply after primary, most of all in Sub-Saharan Africa"),
    code('''fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
for ax, code_, title in [(axes[0], "SE.PRM.CMPT.ZS", "Primary completion"),
                         (axes[1], "SE.SEC.CMPT.LO.ZS", "Lower-secondary completion")]:
    for a in AREAS:
        d = w[(w.indicator_code == code_) & (w.area == a)]
        ax.plot(d.year, d.value, color=COL[a], lw=2.4 if a == "Sub-Saharan Africa" else 1.6)
        ax.annotate(f"{a} {d.value.iloc[-1]:.0f}%", (d.year.iloc[-1], d.value.iloc[-1]), xytext=(4, 0),
                    textcoords="offset points", fontsize=7, color=COL[a], va="center")
    ax.set_title(title); ax.set_ylim(20, 100); ax.set_xlim(2000, 2031)
axes[1].scatter([2021], [68], color=RED, marker="D", zorder=5)
axes[1].annotate("Nigeria 68% (MICS 2021)", (2021, 68), xytext=(4, -10), textcoords="offset points", fontsize=7, color=RED)
axes[0].set_ylabel("% of cohort")
plt.tight_layout(); plt.show()'''),
    md("## Learning poverty and gender parity"),
    code('''lp = w[(w.indicator_code == "SE.LPV.PRIM") & (w.year == 2019) & w.area.isin(AREAS)].sort_values("value")
gp = (w[w.indicator_code.isin(["SE.ENR.PRIM.FM.ZS", "SE.ENR.SECO.FM.ZS"]) & w.area.isin(AREAS + ["Nigeria"])]
      .sort_values("year").groupby(["indicator", "area"]).tail(1).pivot(index="area", columns="indicator", values="value"))
fig, ax = plt.subplots(figsize=(6, 2.4))
ax.barh(lp.area, lp.value, color=[COL[a] for a in lp.area], height=0.55)
for y, v in enumerate(lp.value):
    ax.text(v + 1, y, f"{v:.0f}%", va="center", fontsize=8)
ax.set_xlim(0, 100); ax.set_title("Learning poverty, 2019 (share of 10-year-olds who cannot read a simple text)")
plt.tight_layout(); plt.show()
gp.round(2)'''),
    md("""
**Takeaways for Klasora**

* Sub-Saharan Africa has the lowest lower-secondary completion and the highest learning poverty of the regions shown,
  so the primary-to-secondary step and learning quality are where resources are most often wasted.
* Nigeria (MICS 2021): primary completion 73% falls to 68% at junior secondary, and only 27% of children aged 7–14
  have foundational reading. Klasora therefore covers primary *and* junior secondary allocation, weights by learning
  poverty, and targets reusable materials (notebook 06).
* Gender parity in primary enrolment is close to 1 in the aggregates; Sub-Saharan Africa's secondary parity is
  lower (see table). Within Nigeria, state-level gaps are large (notebook 06).
"""),
]

NOTEBOOKS["06_retention_gender_learning_sustainability.ipynb"] = [
    md("""
# 06 · Retention, gender, learning and sustainability targeting

Covers the remaining track objectives with published state data:

* **Retention:** MICS 2021 primary vs junior secondary completion; JSS-age out-of-school (MICS rate × UBEC 2022
  population 12–14); public JSS 1 places per Primary 6 completer (UBEC 2022 Tables 4.8 and 5.1).
* **Gender:** girls per boy enrolled (UBEC Table 1.4), girls' foundational reading (MICS 2021).
* **Learning:** foundational reading and numeracy (MICS 2021, ages 7–14).
* **Sustainability:** where sustainability curricula and reusable materials should go first
  (`klasora/sustainability.py`): flood exposure (NIHSA 2026), learning gap, JSS Basic Science textbook gap.
"""),
    code(SETUP),
    code('''s = compute_gaps(load_units("state"), PARAMS)
print(f"Primary completion 73% -> JSS completion 68% nationally (MICS 2021, p.8)")
print(f"JSS-age children out of school (derived): {s.jss_oos.sum():,.0f} (MICS publishes 3,917,000)")
print(f"Public JSS1 2022 per P6 completer 2021: {s.jss1_enrol_2022.sum() / s.p6_completed_2021.sum():.3f}")
print(f"Public JSS: {s.jss_enrol.sum() / s.jss_teachers.sum():.1f} learners per teacher, "
      f"{s.jss_enrol.sum() / s.jss_classrooms.sum():.1f} per classroom")
s.nlargest(8, "completion_drop_pp")[["unit_name", "primary_completion_pct", "jss_completion_pct", "completion_drop_pp",
                                     "jss_oos_rate_pct", "jss_oos"]]'''),
    code('''d = s.sort_values("jss_completion_pct")
fig, ax = plt.subplots(figsize=(7, 7))
ax.hlines(d.unit_name, d.jss_completion_pct, d.primary_completion_pct, color=GRAY, lw=2)
ax.scatter(d.primary_completion_pct, d.unit_name, color=BLUE, s=22, label="Primary", zorder=3)
ax.scatter(d.jss_completion_pct, d.unit_name, color=RED, s=22, label="Junior secondary", zorder=3)
ax.set_xlabel("Completion rate, % (MICS 2021)"); ax.legend(loc="lower right", frameon=False)
ax.set_title("Completion falls between primary and junior secondary, most in the North")
plt.tight_layout(); plt.show()'''),
    md("## Gender"),
    code('''g = s[["unit_name", "pry_gpi", "jss_gpi", "reading_female_pct", "reading_male_pct"]].copy()
g["girls_jss1_per_p6"] = s.jss1_enrol_2022_female / s.p6_completed_2021_female
print(f"National girls per boy enrolled: primary {s.pry_enrol_female.sum() / s.pry_enrol_male.sum():.3f}, "
      f"JSS {s.jss_enrol_female.sum() / s.jss_enrol_male.sum():.3f}")
g.sort_values("pry_gpi").head(8).round(2)'''),
    md("## Learning"),
    code('''fig, ax = plt.subplots(figsize=(6.5, 4.2))
ax.scatter(s.reading_total_pct, s.oos_rate * 100, s=26, color=BLUE, edgecolor="white", lw=0.8)
for _, r in s.nsmallest(5, "reading_total_pct").iterrows():
    ax.annotate(r.unit_name, (r.reading_total_pct, r.oos_rate * 100), xytext=(4, 2), textcoords="offset points", fontsize=7)
ax.set_xlabel("Children 7-14 with foundational reading, % (MICS 2021)"); ax.set_ylabel("Primary out-of-school rate, %")
ax.set_title("Where children are out of school, those in school are also learning least")
plt.tight_layout(); plt.show()
print("Spearman:", round(s.reading_total_pct.corr(s.oos_rate, method="spearman"), 2))'''),
    md("## Sustainability targeting (core) and resource waste avoided"),
    code('''from klasora.sustainability import Rollout, rollout
t, m = rollout(Rollout())
for k in ("targeted", "even"):
    print(k, {a: round(b) if isinstance(b, float) else b for a, b in m[k].items()})
print("targeting gain (score-weighted reach):", f"{m['targeting_gain']:+.0%}")
t.head(10)[["unit_name", "score", "pts_dropout", "pts_pressure", "pts_volume", "pry_gpi", "learners_targeted"]].round(2)'''),
    md("### Sensitivity of waste avoided to the assumptions (one at a time)"),
    code('''rows = []
for name, kw in {"base": {}, "2 books/learner": {"books_per_learner": 2}, "5 books/learner": {"books_per_learner": 5},
                 "2 reuse cycles": {"reuse_cycles": 2}, "5 reuse cycles": {"reuse_cycles": 5},
                 "₦800 per book": {"cost_per_book_ngn": 800}, "₦3,000 per book": {"cost_per_book_ngn": 3000}}.items():
    tg = rollout(Rollout(**kw))[1]["targeted"]
    rows.append({"case": name, "learners": tg["learners_reached"], "books_not_printed": tg["textbooks_not_printed"],
                 "cost_avoided_bn": tg["cost_avoided_ngn"] / 1e9, "paper_t": tg["paper_avoided_tonnes"]})
pd.DataFrame(rows).round(2)'''),
    md("""
With a fixed budget, cheaper books reach more learners, and more reuse cycles multiply the books not reprinted. The
waste-avoided estimate is therefore an assumption-driven range, shown as such in the app. **Targeting** changes
*where* the learners are, not how many, so its benefit is measured as score-weighted reach.
"""),
]



NOTEBOOKS["07_global_lens_provided_datasets.ipynb"] = [
    md("""
# 07 · Global Lens on the provided datasets: benchmarking and clustering

Uses the four datasets provided for the Education track (`data/raw/provided/`, unchanged):
`gender_edu_gap`, `out_of_school_children`, `learning_adjusted_years`, `basic_edu_share`.
Peer membership: World Bank country classification (external, cited). Processing: `scripts/build_global_lens.py`.

**Rules followed:** no imputation; every value carries its year and a quality tag; gender rows before 1990 excluded
(they look modelled); **no modelling beyond peer benchmarking and k-means clustering**.
"""),
    code(SETUP),
    code('''P = ROOT / "data/raw/provided"
for f in ["gender_edu_gap", "out_of_school_children", "learning_adjusted_years", "basic_edu_share"]:
    d = pd.read_csv(P / f"{f}.csv")
    print(f"{f:<26} rows {len(d):>5}  entities {d.Entity.nunique():>3}  years {d.Year.min()}–{d.Year.max()}  "
          f"Nigeria rows {(d.Entity == 'Nigeria').sum()}")
checks = json.loads((ROOT / "data/processed/global_lens_checks.json").read_text())
{k: checks[k] for k in ["gender_rows_pre1990_excluded", "countries_in_latest", "coverage", "lays_carried_forward_countries"]}'''),
    md("## Data-gap register for Nigeria (from the provided files)"),
    code('''pd.Series(checks["nigeria"]).to_frame("Nigeria")'''),
    md("""
* Primary net enrolment by sex exists only to **2010** (tagged *sparse*); there is **no secondary** series (*missing*).
* LAYS 2018 and 2020 are **identical** (5.04): tagged *carried forward*. The same pattern affects 20 countries.
* Nigeria is **absent** from `out_of_school_children`: in-country analysis uses MICS 2021 (external, cited).
"""),
    md("## Benchmarks: Nigeria against its peer groups"),
    code('''from klasora.global_lens import benchmark, cluster_profiles, clusters, latest
rows = []
for g in ["Sub-Saharan Africa", "Lower-middle income", "Low income"]:
    for ind in ["lays", "no_formal_2020", "pri_ner", "pri_gpi", "sec_ner"]:
        b = benchmark("Nigeria", g, ind)
        rows.append({"peer group": g, "indicator": b["indicator"], "Nigeria": b["value"], "year": b["year"],
                     "quality": b["quality"], "peer median": b["peer_median"], "n peers": b["peers_with_data"],
                     "share of peers doing worse": b.get("share_of_peers_doing_worse")})
pd.DataFrame(rows).round(3)'''),
    code('''lat = latest()
ssa = lat[lat.region == "Sub-Saharan Africa"].dropna(subset=["pri_gpi"]).sort_values("pri_gpi")
fig, ax = plt.subplots(figsize=(7, 7))
ax.barh(ssa.entity, ssa.pri_gpi, color=[RED if e == "Nigeria" else GRAY for e in ssa.entity], height=0.6)
ax.axvline(1, color=INK, ls="--", lw=1)
ax.set_xlabel("Girls ÷ boys, primary net enrolment (latest year ≥ 1990; Nigeria 2010)")
ax.set_title("Gender parity in primary enrolment, Sub-Saharan Africa")
plt.tight_layout(); plt.show()'''),
    md("## Clustering (k-means on standardised indicators; countries with complete data only)"),
    code('''print("features:", checks["cluster_features"])
print("clustered:", checks["clustered_countries"], "| left out (incomplete, not imputed):", checks["excluded_from_clustering_incomplete"])
print("silhouette by k:", {k: round(v, 3) for k, v in checks["silhouette_by_k"].items()}, "-> k =", checks["k_chosen"])
cluster_profiles().round(2)'''),
    code('''c = clusters()
fig, ax = plt.subplots(figsize=(6.8, 4.6))
cols = {1: RED, 2: "#e8a33d", 3: "#1ba7a0", 4: BLUE}
for k, d in c.groupby("cluster"):
    ax.scatter(d.no_formal_2020, d.lays, s=22, color=cols[k], label=f"Cluster {k}", alpha=0.8, edgecolor="white", lw=0.5)
n = c[c.entity == "Nigeria"].iloc[0]
ax.scatter([n.no_formal_2020], [n.lays], s=90, color=INK, marker="D", zorder=5)
ax.annotate("Nigeria", (n.no_formal_2020, n.lays), xytext=(6, 4), textcoords="offset points", fontsize=8)
ax.set_xlabel("Population with no formal education, 2020 (%)"); ax.set_ylabel("Learning-adjusted years of schooling")
ax.legend(frameon=False, fontsize=7); ax.set_title("Country clusters on the provided indicators")
plt.tight_layout(); plt.show()
peers = lat.set_index("code").loc[n.nearest_peers.split(","), ["entity", "lays", "no_formal_2020", "pri_ner", "pri_gpi"]]
print("Nigeria: cluster", int(n.cluster)); peers.round(2)'''),
    md("""
**Reading this.** Clusters are numbered from lowest to highest learning-adjusted schooling. k = 3 and k = 4 have almost
equal silhouette scores, so the cluster boundaries are indicative. Nigeria's nearest peers are comparators for policy
learning, not predictions. Nigeria's figures rest on a 2010 enrolment value and a carried-forward LAYS value, as tagged.
"""),
    md("""
## Global trends (aggregate rows of the provided datasets)

The provided files include World Bank region and income-group aggregates. The seven regions sum exactly to the World
row in every year (checked below), so regional shares are internally consistent. The *no formal education* aggregate
rows are **not** used: their 1990–2010 and 2015–2020 values appear to come from different sources (World rises from
18.5% in 2000 to 21.5% in 2010).
"""),
    code('''from klasora.global_lens import enrolment_by_region, global_trends_summary, gpi_change, oos_by_region
o = oos_by_region()
chk = o.groupby("year").agg(regions=("value", "sum"), world=("world", "first"))
print("regions sum to World in every year:", bool(((chk.regions / chk.world - 1).abs() < 1e-6).all()))
T = global_trends_summary()
pd.Series({k: (round(v, 3) if isinstance(v, float) else v) for k, v in T.items()}).to_frame("value")'''),
    code('''wide = o.pivot(index="year", columns="region", values="value") / 1e6
order = ["Sub-Saharan Africa", "South Asia", "East Asia and Pacific", "Middle East and North Africa",
         "Latin America and Caribbean", "Europe and Central Asia", "North America"]
colors = [RED, "#e8a33d", "#1ba7a0"] + [GRAY] * 4
fig, ax = plt.subplots(figsize=(7.2, 4))
ax.stackplot(wide.index, [wide[r] for r in order], labels=order, colors=colors, alpha=0.9)
ax.set_ylabel("Out-of-school children and youth (millions)")
ax.set_title(f"Down {abs(T['oos_world_change']):.0%} since {T['oos_first_year']}, flat since 2015; "
             f"Sub-Saharan Africa now {T['ssa_share_last']:.0%}")
ax.legend(frameon=False, fontsize=7, loc="upper right"); plt.tight_layout(); plt.show()'''),
    code('''g = gpi_change("Primary").merge(gpi_change("Secondary")[["group", "first", "last"]], on="group",
                                  suffixes=("_primary", "_secondary"))
g[["kind", "group", "first_year", "first_primary", "last_year", "last_primary", "quality", "first_secondary",
   "last_secondary"]].round(3)'''),
    code('''se = enrolment_by_region("Secondary").pivot(index="year", columns="group", values="value")
fig, ax = plt.subplots(figsize=(7, 3.6))
for col in se.columns:
    hi = col in ("Sub-Saharan Africa", "World")
    ax.plot(se.index, se[col], color=RED if col == "Sub-Saharan Africa" else (INK if col == "World" else GRAY),
            lw=2.2 if hi else 0.9, ls="--" if col == "World" else "-", alpha=1 if hi else 0.6, label=col if hi else None)
ax.set_ylabel("Secondary net enrolment (%)"); ax.legend(frameon=False, fontsize=8)
ax.set_title("Most children in Sub-Saharan Africa never reach secondary school"); plt.tight_layout(); plt.show()'''),
    md("""
**Reading this.** Progress against out-of-school numbers has stalled since 2015, and what remains is concentrated in
Sub-Saharan Africa, where secondary enrolment is about half the world level. Gender gaps have narrowed almost
everywhere but persist at secondary level in the poorest countries. Spreading resources evenly no longer reaches the
children who are left; targeting does. That motivates the in-country tools in notebooks 03–06 and 08.
"""),
]


# ---------------------------------------------------------------------------------------------
NOTEBOOKS["08_repair_learning_curriculum_tanzania.ipynb"] = [
    md("""
# 08 · Repair before build, learning quality, the sustainability curriculum, and Tanzania

**Klasora** · Team Future Imagined (Azeez Aremu, Odusanya Uthman, Kojo Gankui) · 10Alytics Global Hackathon 2026

Four analyses added on 29 Nov, each using the same `klasora` code as the app:

1. **Repair before build** (SDG 12.5): classrooms in bad condition, repair vs replace, and the optimiser with a
   reserved repair budget. Repairs make pupils already enrolled safer; they add no places.
2. **Learning quality** (SDG 4.1, 4.5): MICS 2021 foundational reading and numeracy by state, sex, location and wealth.
3. **Sustainability curriculum** (SDG 12.8) beside reusable textbooks (SDG 12.5).
4. **A second country**: Tanzania Mainland from BEST 2022 and DHS 2022, at Tanzania's own standards.

Unit costs throughout are **labelled assumptions** (no official figures); all results are scenarios, not predictions.
"""),
    code(SETUP),
    md("## 1 · Repair before build"),
    code('''from klasora.model.condition import repair_ledger, same_money, with_condition
led = repair_ledger("state")
pd.Series({k: round(v, 3) for k, v in led.items()}).to_frame("Nigeria, public primary (UBEC 2022 T3.2)")'''),
    code('''s = with_condition(compute_gaps(load_units("state"), PARAMS), "state")
s["bad_share"] = s.classrooms_bad / s.classrooms
top = s.sort_values("bad_share")
fig, ax = plt.subplots(figsize=(7, 6.5))
ax.barh(top.unit_name, top.bad_share * 100, color=[RED if v > 0.55 else GRAY for v in top.bad_share], height=0.6)
ax.axvline(led["bad_share"] * 100, color=INK, ls="--", lw=1)
ax.set_xlabel("Share of public primary classrooms in bad condition (%)")
ax.set_title(f"{led['bad_share']:.0%} of classrooms nationally ({led['classrooms_bad']:,.0f}) are in bad condition")
plt.tight_layout(); plt.show()'''),
    code('''from klasora.optimiser.scenarios import ScenarioInput, run_scenario
B = run_scenario(ScenarioInput("state", 500_000, 13_000, 194_876, commit_classrooms=True)).metrics
D = run_scenario(ScenarioInput("state", 600_000, 13_000, 194_876, commit_classrooms=True,
                               repair_budget_ngn_million=100_000))
m = D.metrics
print(f"Scenario D: {m['classrooms_repaired']:,.0f} classrooms repaired; {m['learners_made_safe']:,.0f} pupils moved "
      f"into safe rooms; replacement cost avoided N{m['replacement_cost_avoided'] / 1e3:,.1f}bn")
print(f"Places for out-of-school children: B {B['places_created']:,.0f} vs D {m['places_created']:,.0f} "
      "(repairs add no seats; the small difference is solver rounding)")
D.allocation.nlargest(6, "repaired_classrooms")[["unit_name", "repaired_classrooms", "learners_made_safe"]]'''),
    code('''sm = same_money(100_000)
print(f"N100bn repairs {sm['repaired']:,.0f} classrooms (about {sm['pupils_made_safer']:,.0f} pupils at the national "
      f"average of {sm['pupils_per_bad_room']:.0f} per room) or builds {sm['new_classrooms']:,.0f} new classrooms "
      f"({sm['new_seats']:,.0f} new seats, which also need teachers). Repair is {sm['ratio']:.1f}x cheaper per classroom.")'''),
    md("""
**Reading this.** Half of Nigeria's public primary classrooms are in bad condition. Repairing is about 2.8× cheaper
per classroom than building, and protects buildings already paid for; building is what adds places. Klasora does both
from separate budgets. Kano receives the most repairs and is one of the states flagged for enrolment above its 6–11
population, so its pupils-per-room figure may be inflated.
"""),
    md("## 2 · Learning quality (MICS 2021, children aged 7–14)"),
    code('''from klasora.learning import associations, learning_priority_effect, learning_table, national
R, N = national("reading"), national("numeracy")
summary = {}
for name, v in {"Reading": R, "Numeracy": N}.items():
    row = {"all": round(v["total"], 1), "girls": round(v["female"], 1), "boys": round(v["male"], 1)}
    for pair, d in v["pairs"].items():
        a, b = pair.split("_vs_")
        row[f"{a} vs {b} ({d['states']} states)"] = f"{d[a]:.1f} vs {d[b]:.1f}"
    summary[name] = row
pd.DataFrame(summary)'''),
    code('''lt = learning_table()
fig, ax = plt.subplots(figsize=(6.8, 4.4))
ax.scatter(lt.oos_rate * 100, lt.reading_total_pct, s=lt.learners / lt.learners.max() * 300 + 15, color=BLUE,
           alpha=0.6, edgecolor="white")
for _, r in lt[(lt.reading_total_pct <= lt.reading_total_pct.nsmallest(4).max()) | (lt.reading_total_pct > 60)].iterrows():
    ax.annotate(r.unit_name, (r.oos_rate * 100, r.reading_total_pct), fontsize=7, xytext=(4, 2), textcoords="offset points")
rho = associations("reading").set_index("indicator").loc["oos_rate", "rho"]
ax.set_xlabel("Out-of-school rate (%)"); ax.set_ylabel("Children who can read (%)")
ax.set_title(f"Reading is lowest where most children are out of school (Spearman {rho:+.2f}; association only)")
plt.tight_layout(); plt.show()
associations("reading").round(2)'''),
    code('''eff = learning_priority_effect()
pd.DataFrame({k: eff[k] for k in ("balanced", "learning")}).T[["classrooms_share", "teachers_share", "places_in_low",
                                                               "places_total"]]'''),
    md("""
**Reading this.** 28% of children aged 7–14 can read (population-weighted state rates; our calculation). The gaps by
location and wealth are far wider than by sex. Poorest-versus-richest compares only the 9 states that report both
groups. Choosing the learning-poverty priority shifts a modest share of new classrooms (19% → 23%) to the 10
lowest-reading states, because new teachers already go mostly to these crowded states.
"""),
    md("## 3 · Sustainability curriculum (SDG 12.8) beside reusable textbooks (SDG 12.5)"),
    code('''from klasora.sustainability import Curriculum, Rollout, curriculum_rollout, rollout
t, tm = rollout(Rollout())
ct, cm = curriculum_rollout(Curriculum(), Rollout())
pd.DataFrame({"Curriculum, N0.5bn (targeted)": cm["targeted"], "Curriculum (even split)": cm["even"]}).round(1)'''),
    code('''both = t[["unit_name", "score", "learners_targeted"]].merge(ct[["unit_name", "classes_targeted"]], on="unit_name")
print(f"Textbooks: {tm['targeted']['learners_reached']:,.0f} learners, {tm['targeted']['textbooks_not_printed']:,.0f} "
      f"books not reprinted, {tm['targeted']['paper_avoided_tonnes']:,.0f} t paper; targeting gain {tm['targeting_gain']:+.0%}")
both[both.classes_targeted > 0].round(1)'''),
    md("## 4 · A second country: Tanzania Mainland"),
    code('''from klasora.countries import country_params
from klasora.optimiser.scenarios import baseline_comparison
b = pd.read_csv(ROOT / "data/raw/manual/tz_best2022_region_primary_gov.csv")
print("BEST 2022 sums:", {c: int(b[c].sum()) for c in ["schools_gov", "enrol", "teachers", "classrooms"]},
      "(printed Grand Totals: 17,181 / 10,872,508 / 173,276 / 141,749)")
tp = country_params("tz_region")
print("Standards:", tp["target_ltr"].value, "pupils per teacher,", tp["target_lcr"].value, "per classroom (BEST 2022)")
tz = compute_gaps(load_units("tz_region"), tp)
pd.Series(national_summary(tz)).round(1).to_frame("Tanzania Mainland")'''),
    code('''tz = tz.sort_values("ltr")
fig, ax = plt.subplots(figsize=(7, 5.5))
ax.barh(tz.unit_name, tz.ltr, color=[RED if v > 70 else GRAY for v in tz.ltr], height=0.6)
ax.axvline(45, color=INK, ls="--", lw=1)
ax.set_xlabel("Learners per teacher, government primary (BEST 2022); dashed line = 1:45 standard")
ax.set_title(f"Tanzania Mainland: {(tz.ltr > 45).sum()} of {len(tz)} regions are above the 1:45 standard")
plt.tight_layout(); plt.show()'''),
    code('''r = run_scenario(ScenarioInput("tz_region", 500_000, 5_000, 30_000))
print({k: round(r.metrics[k]) for k in ("new_teachers", "new_classrooms", "places_created", "learners_to_target")},
      f"learners per teacher {r.metrics['ltr_before']:.1f} -> {r.metrics['ltr_after']:.1f}")
baseline_comparison(r)[["strategy", "places_created", "learners_to_target", "ltr_after"]].round(1)'''),
    md("""
**Reading this.** The same data contract, gap model and optimiser run on Tanzania with its own standards (45:1) and
costs in shillings (labelled assumptions). Out-of-school children are estimated from DHS 2022 attendance (about 2.1M);
BEST's administrative enrolment implies far fewer, and the app says so. Adding a country is a data task: one table,
one boundary file, one entry in `klasora/countries.py`.
"""),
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
