"""Agent tools: thin, deterministic wrappers over the data and the optimiser.

Every number the agent may state comes out of one of these functions. Outputs are plain JSON
so they can be shown in the UI ("show working"), recorded for offline replay and re-executed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from klasora.config import PARAMS, PRESETS
from klasora.data import load_units
from klasora.impact.metrics import METRIC_DEFINITIONS
from klasora.model.gaps import compute_gaps, national_summary
from klasora.optimiser.scenarios import ScenarioInput, baseline_comparison, get_scenario, run_scenario
from klasora.schema import METRIC_COLUMNS
from klasora.global_lens import INDICATORS as GL_INDICATORS, PEER_GROUPS, benchmark as gl_benchmark
from klasora.model.scores import RETENTION, retention_risk
from klasora.sustainability import Curriculum, Rollout, curriculum_rollout, rollout


class ToolError(ValueError):
    """Bad tool input; returned to the model as an is_error tool_result."""


@dataclass
class ToolContext:
    level: str = "state"


GAP_METRICS = {
    "oos": ("oos", "Primary-age out-of-school children"),
    "oos_rate": ("oos_rate", "Out-of-school children as a share of primary-age population"),
    "teacher_gap": ("overcrowding_teacher_gap", "Teachers needed to bring current learners to the target ratio"),
    "teacher_gap_full": ("teacher_gap_full", "Teachers needed if all out-of-school children enrolled"),
    "classroom_gap_full": ("classroom_gap_full", "Classrooms needed if all out-of-school children enrolled"),
    "ltr": ("ltr", "Learners per teacher"),
    "lcr": ("lcr", "Learners per classroom"),
    "teacher_surplus": ("teacher_surplus", "Teachers above what current learners need at the target ratio"),
    # state level only (published MICS 2021 / UBEC 2022 / NIHSA 2026 columns)
    "reading": ("reading_total_pct", "% of children 7-14 with foundational reading (MICS 2021)"),
    "jss_completion": ("jss_completion_pct", "Junior secondary completion rate, % (MICS 2021)"),
    "completion_drop": ("completion_drop_pp", "Primary minus JSS completion, percentage points (MICS 2021)"),
    "jss_oos": ("jss_oos", "JSS-age (12-14) children out of school (MICS 2021 rate x UBEC 2022 population)"),
    "girls_per_boy_primary": ("pry_gpi", "Girls enrolled per boy, public primary (UBEC 2022)"),
    "girls_per_boy_jss": ("jss_gpi", "Girls enrolled per boy, public JSS (UBEC 2022)"),
    "flood_risk": ("flood_high_risk_lga_share", "Share of LGAs at high flood risk (NIHSA 2026)"),
    "gender_gap": ("gender_gap", "Gender gap: mean |1 - girls/boys| for public primary and JSS enrolment (UBEC 2022)"),
    "retention_risk": ("retention_risk", "Retention-risk index 0-1 (completion drop, JSS OOS, gender gap, OOS, LTR)"),
    "stress_score": ("stress_score", "Stress score 0-1 (learners/teacher, learners/classroom, OOS rate, gender gap)"),
}

TOOL_DEFINITIONS = [
    {
        "name": "get_gap_summary",
        "description": (
            "Rank states (or LGAs) by an education gap metric and return national totals. Use this to answer "
            "'where are the biggest gaps' questions. Returns values with data source, vintage and a modelled flag."),
        "input_schema": {
            "type": "object",
            "properties": {
                "metric": {"type": "string", "enum": list(GAP_METRICS),
                           "description": "Which gap to rank by."},
                "top_n": {"type": "integer", "minimum": 1, "maximum": 40, "description": "Rows to return (default 10)."},
                "state": {"type": "string", "description": "Optional: restrict to one state (name or code)."},
                "ascending": {"type": "boolean", "description": "Rank smallest first (default false)."},
            },
            "required": ["metric"],
        },
    },
    {
        "name": "get_unit_profile",
        "description": "All inputs and derived gaps for one state or LGA, with the source and vintage of each field.",
        "input_schema": {
            "type": "object",
            "properties": {"unit": {"type": "string", "description": "Unit id (e.g. 'NG-KN') or name (e.g. 'Kano')."}},
            "required": ["unit"],
        },
    },
    {
        "name": "run_scenario",
        "description": (
            "Run the Klasora optimiser: decide where new teachers and classrooms (and, at LGA level, within-state "
            "teacher redeployment) should go to maximise out-of-school children placed plus overcrowding relieved, "
            "within a budget and policy caps. Returns a scenario_id, headline metrics, the top allocations, notes and "
            "every assumption used. Results are scenarios, not predictions. Costs are in NGN million."),
        "input_schema": {
            "type": "object",
            "properties": {
                "budget_ngn_million": {"type": "number", "minimum": 0, "description": "Total budget in NGN million."},
                "preset": {"type": "string", "enum": list(PRESETS),
                           "description": "Optional policy preset that sets classroom/teacher caps."},
                "max_classrooms": {"type": "integer", "minimum": 0, "description": "Cap on new classrooms."},
                "max_new_teachers": {"type": "integer", "minimum": 0, "description": "Cap on new teachers hired."},
                "commit_classrooms": {"type": "boolean",
                                      "description": "Build exactly max_classrooms (a fixed policy commitment)."},
                "redeploy": {"type": "boolean", "description": "Allow within-state teacher redeployment (LGA level only)."},
                "quality_weight": {"type": "number", "minimum": 0, "maximum": 1,
                                   "description": "0 = only places for out-of-school children; 1 = overcrowding relief valued equally."},
                "equity_weight": {"type": "number", "minimum": 0, "maximum": 2,
                                  "description": "Extra weight for low-access areas."},
                "uptake": {"type": "number", "minimum": 0, "maximum": 1,
                           "description": "Share of new places expected to be filled."},
                "horizon_years": {"type": "number", "minimum": 1, "maximum": 10,
                                  "description": "Years of teacher salary counted against the budget."},
                "top_n": {"type": "integer", "minimum": 1, "maximum": 40, "description": "Allocation rows to return (default 10)."},
                "retention_weight": {"type": "number", "minimum": 0, "maximum": 2,
                                     "description": "Extra weight on high primary→JSS retention-risk states."},
                "learning_weight": {"type": "number", "minimum": 0, "maximum": 2,
                                    "description": "Extra weight on states with low foundational reading."},
                "states": {"type": "array", "items": {"type": "string"},
                           "description": "Optional: restrict the allocation to these states (exact names)."},
                "repair_budget_ngn_million": {
                    "type": "number", "minimum": 0,
                    "description": "Optional part of the budget reserved for repairing classrooms in bad condition "
                                   "(UBEC 2022: 195,183 of 408,194 public primary classrooms). Repairs make pupils "
                                   "already in those classrooms safer; they add no new places. Reported as "
                                   "classrooms_repaired, learners_made_safe and replacement_cost_avoided."},
            },
            "required": ["budget_ngn_million"],
        },
    },
    {
        "name": "compare_scenarios",
        "description": "Side-by-side headline metrics for scenarios already run (by scenario_id).",
        "input_schema": {
            "type": "object",
            "properties": {"scenario_ids": {"type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 6}},
            "required": ["scenario_ids"],
        },
    },
    {
        "name": "compare_to_baselines",
        "description": (
            "Compare a scenario's optimised allocation against naive strategies (proportional to population; "
            "biggest-need-first) given the same numbers of new teachers and classrooms."),
        "input_schema": {
            "type": "object",
            "properties": {"scenario_id": {"type": "string"}},
            "required": ["scenario_id"],
        },
    },
    {
        "name": "plan_sustainability_rollout",
        "description": (
            "Sustainability targeting (core SDG 12 tool): rank states by a 0-100 targeting score (dropout risk, "
            "resource pressure, learner volume; optional flood exposure) and model a reusable-textbook rollout. "
            "Returns the ranking with component points, learners reached, textbooks not newly printed, cost and paper "
            "avoided, and targeted (top-N states) vs spread evenly. All rollout inputs are labelled assumptions."),
        "input_schema": {
            "type": "object",
            "properties": {
                "budget_ngn": {"type": "number", "minimum": 0, "description": "Rollout budget in naira (default 1.5e9)."},
                "books_per_learner": {"type": "number", "minimum": 1, "maximum": 6},
                "reuse_cycles": {"type": "number", "minimum": 1, "maximum": 6},
                "cost_per_book_ngn": {"type": "number", "minimum": 100, "maximum": 10000},
                "top_n": {"type": "integer", "minimum": 1, "maximum": 37},
                "weight_dropout": {"type": "number", "minimum": 0, "maximum": 2},
                "weight_pressure": {"type": "number", "minimum": 0, "maximum": 2},
                "weight_volume": {"type": "number", "minimum": 0, "maximum": 2},
                "weight_flood": {"type": "number", "minimum": 0, "maximum": 2},
                "curriculum_budget_ngn": {
                    "type": "number", "minimum": 0,
                    "description": "Optional budget in naira for the sustainability CURRICULUM (SDG 12.8): class kits "
                                   "of reusable readers + teacher guide, and one teacher trained per class, in the "
                                   "same targeted states. Reported as classes_equipped, teachers_trained, "
                                   "learner_years and cost_per_learner_year_ngn."},
            },
        },
    },
    {
        "name": "retention_risk_ranking",
        "description": ("Rank states by primary-to-junior-secondary retention risk (0-100 index of completion drop, "
                        "JSS out-of-school rate, gender gap, primary out-of-school density and learners per teacher), "
                        "with each component and gender parity. Completion rates are MICS 2021; the funnel is a proxy."),
        "input_schema": {"type": "object", "properties": {"top_n": {"type": "integer", "minimum": 1, "maximum": 37}}},
    },
    {
        "name": "global_benchmark",
        "description": ("Benchmark a country against a peer group on the PROVIDED global datasets (learning-adjusted "
                        "years, no formal education, primary/secondary net enrolment, gender parity, girls' share of "
                        "out-of-school). Returns value, year, data-quality tag, peer median, IQR and share of peers "
                        "doing worse. Missing data is reported as missing, never imputed."),
        "input_schema": {
            "type": "object",
            "properties": {
                "country": {"type": "string"},
                "peer_group": {"type": "string", "enum": list(PEER_GROUPS)},
                "indicators": {"type": "array", "items": {"type": "string", "enum": list(GL_INDICATORS)}},
            },
            "required": ["country"],
        },
    },
    {
        "name": "explain_assumptions",
        "description": "List every model parameter (value, status, note), metric definitions, and the data sources and vintages in use.",
        "input_schema": {"type": "object", "properties": {}},
    },
]


# --- helpers -----------------------------------------------------------------

def _clean(v):
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        if math.isnan(v) or math.isinf(v):
            return None
        return round(float(v), 2) if abs(v) < 100 else round(float(v))
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_clean(x) for x in v]
    return v


def _records(df: pd.DataFrame, cols: list[str]) -> list[dict]:
    cols = list(dict.fromkeys(cols))  # de-duplicate, keep order
    return [_clean(r) for r in df[cols].to_dict(orient="records")]


STATE_ONLY_COLS = ["gender_gap", "pry_gpi", "jss_gpi", "stress_score", "reading_total_pct", "jss_completion_pct", "primary_completion_pct", "completion_drop_pp",
                   "jss_oos", "jss_oos_rate_pct", "pry_gpi", "jss_gpi", "flood_high_risk_lga_share"]


def _gaps(ctx: ToolContext) -> pd.DataFrame:
    df = compute_gaps(load_units(ctx.level), PARAMS)
    if ctx.level == "jss":  # JSS rows are states: attach the state-level retention/gender/learning measures
        st = load_units("state").set_index("unit_name")[STATE_ONLY_COLS]
        df = df.drop(columns=[c for c in STATE_ONLY_COLS if c in df]).join(st, on="unit_name")
    return df


def _find_unit(df: pd.DataFrame, key: str) -> pd.Series:
    k = key.strip().lower()
    for col in ("unit_id", "unit_name", "state_code", "state_name"):
        hit = df[df[col].astype(str).str.lower() == k]
        if len(hit) == 1:
            return hit.iloc[0]
    hit = df[df["unit_name"].str.lower().str.contains(k, regex=False)]
    if len(hit) == 1:
        return hit.iloc[0]
    if len(hit) > 1:
        raise ToolError(f"'{key}' is ambiguous: {hit['unit_name'].tolist()[:8]}")
    raise ToolError(f"No unit matches '{key}'.")


def _data_provenance(df: pd.DataFrame) -> dict:
    out = {}
    for c in METRIC_COLUMNS:
        out[c] = {"sources": sorted(df[f"{c}_source"].astype(str).unique().tolist()),
                  "vintages": sorted(df[f"{c}_vintage"].astype(str).unique().tolist())}
    return {"fields": out, "rows_modelled": int(df["is_modelled"].sum()), "rows_total": int(len(df))}


# --- tools -------------------------------------------------------------------

def get_gap_summary(ctx: ToolContext, metric: str, top_n: int = 10, state: str | None = None,
                    ascending: bool = False) -> dict:
    if metric not in GAP_METRICS:
        raise ToolError(f"Unknown metric '{metric}'. Use one of {list(GAP_METRICS)}.")
    col, label = GAP_METRICS[metric]
    df = _gaps(ctx)
    if col not in df:
        raise ToolError(f"Metric '{metric}' is only available at state level (use the state view).")
    if state:
        s = state.strip().lower()
        df = df[(df["state_name"].str.lower() == s) | (df["state_code"].str.lower() == s)]
        if df.empty:
            raise ToolError(f"No state matches '{state}'.")
    ranked = df.sort_values(col, ascending=ascending).head(int(top_n))
    return {
        "metric": metric, "metric_label": label, "level": ctx.level,
        "rows": _records(ranked, ["unit_id", "unit_name", "state_name", "zone", col, "learners", "teachers",
                                  "classrooms", "oos", "is_modelled"]
                         + [c for c in ("pry_gpi", "jss_gpi", "gender_gap") if c in ranked]),
        "how_to_read": "Ranked by the metric (highest first unless ascending=true). learners/teachers/classrooms/oos "
                       "refer to the data level in use (primary by default; junior secondary in the JSS view).",
        "national": _clean(national_summary(df)),
        "data_provenance": _data_provenance(ranked),
        "target_ratios": {"learners_per_teacher": PARAMS["target_ltr"].value,
                          "learners_per_classroom": PARAMS["target_lcr"].value},
    }


def get_unit_profile(ctx: ToolContext, unit: str) -> dict:
    row = _find_unit(_gaps(ctx), unit)
    fields = {c: {"value": _clean(row[c]), "source": row[f"{c}_source"], "vintage": row[f"{c}_vintage"]}
              for c in METRIC_COLUMNS}
    derived = {k: _clean(row[k]) for k in ("ltr", "lcr", "oos_rate", "overcrowding_teacher_gap", "teacher_surplus",
                                            "classroom_surplus", "teacher_gap_full", "classroom_gap_full")}
    return {"unit_id": row["unit_id"], "unit_name": row["unit_name"], "state": row["state_name"],
            "zone": row["zone"], "is_modelled": bool(row["is_modelled"]), "fields": fields, "derived": derived}


def _named_flows(res, top_n: int) -> list[dict]:
    """Largest redeployment flows with names and the ratio at each end, so direction is unambiguous."""
    if not len(res.flows):
        return []
    a = res.allocation.set_index("unit_id")
    f = res.flows.sort_values("teachers", ascending=False).head(top_n)
    return [_clean({
        "teachers_moved": r.teachers,
        "FROM_surplus_unit": a.loc[r.from_unit, "unit_name"], "from_state": a.loc[r.from_unit, "state_name"],
        "from_learners_per_teacher_before": a.loc[r.from_unit, "ltr_before"],
        "TO_receiving_unit": a.loc[r.to_unit, "unit_name"],
        "to_learners_per_teacher_before": a.loc[r.to_unit, "ltr_before"],
    }) for r in f.itertuples()]


REPAIR_METRICS = ("classrooms_repaired", "learners_made_safe", "cost_repair", "replacement_cost_avoided")


def _scenario_payload(res, top_n: int) -> dict:
    repair = bool(res.inputs.repair_budget_ngn_million)
    metrics = {k: v for k, v in res.metrics.items() if repair or k not in REPAIR_METRICS}
    # Only inputs that can affect an allocation: repair cost when repairs are on; never the curriculum-kit settings
    assumptions = [p for p in res.assumptions_used()
                   if (repair or p["key"] != "cost_repair") and not p["key"].startswith("kit_")]
    a = res.allocation.copy()
    a["impact"] = a["places"] + a["learners_to_target"]
    top = a[(a["new_teachers"] > 0) | (a["new_classrooms"] > 0) | (a["net_redeployed"] != 0)]
    repairs = (_records(a[a["repaired_classrooms"] > 0].nlargest(top_n, "repaired_classrooms"),
                        ["unit_id", "unit_name", "state_name", "repaired_classrooms", "learners_made_safe", "is_modelled"])
               if repair else None)
    top = top.sort_values("impact", ascending=False).head(top_n)
    return {
        "scenario_id": res.scenario_id,
        "inputs": _clean(res.inputs.as_dict()),
        "metrics": _clean(metrics),
        "top_allocations": _records(top, ["unit_id", "unit_name", "state_name", "new_teachers", "new_classrooms",
                                          "net_redeployed", "places", "learners_to_target", "ltr_before",
                                          "ltr_after", "is_modelled"]),
        "units_receiving_resources": res.metrics["units_receiving_resources"],
        "redeployment_flows": _named_flows(res, top_n),
        **({"top_repairs": repairs} if repair else {}),
        "notes": res.notes,
        "assumptions_used": [{"key": p["key"], "value": p["value"], "unit": p["unit"], "status": p["status"]}
                             for p in assumptions],
        "solver_status": res.solver_status,
        "how_to_read": (
            "Every place is staffed at the target learner-teacher ratio and has a classroom seat, using new, "
            "redeployed, or existing SPARE teachers/classrooms in the same unit (units already below the target "
            "ratio). Places therefore never add to overcrowded classes. The national learners-per-teacher figure can "
            "rise when spare capacity is used, because more children are enrolled with the same teachers. "
            "metrics.idle_seats_used counts places that use existing empty classroom seats."),
        "reminder": "Scenario under stated assumptions, not a prediction. Costs in NGN million.",
    }


def run_scenario_tool(ctx: ToolContext, budget_ngn_million: float, preset: str | None = None,
                      max_classrooms: int | None = None, max_new_teachers: int | None = None,
                      commit_classrooms: bool | None = None, redeploy: bool = False,
                      quality_weight: float | None = None, equity_weight: float | None = None,
                      uptake: float | None = None, horizon_years: float | None = None, top_n: int = 10,
                      states: list[str] | None = None, retention_weight: float | None = None,
                      learning_weight: float | None = None, repair_budget_ngn_million: float = 0.0) -> dict:
    if preset:
        if preset not in PRESETS:
            raise ToolError(f"Unknown preset '{preset}'.")
        p = PRESETS[preset]
        max_classrooms = p.max_classrooms if max_classrooms is None else max_classrooms
        max_new_teachers = p.max_new_teachers if max_new_teachers is None else max_new_teachers
        commit_classrooms = p.commit_classrooms if commit_classrooms is None else commit_classrooms
        if p.repair_budget_ngn_million and not repair_budget_ngn_million:
            repair_budget_ngn_million = p.repair_budget_ngn_million
        if preset == "retention_target" and retention_weight is None:
            retention_weight = 1.5  # same as the app's "Retention target" priority
    overrides = {k: v for k, v in {"quality_weight": quality_weight, "equity_weight": equity_weight,
                                   "uptake": uptake, "horizon_years": horizon_years,
                                   "retention_weight": retention_weight, "learning_weight": learning_weight}.items()
                 if v is not None}
    inp = ScenarioInput(level=ctx.level, budget_ngn_million=float(budget_ngn_million),
                        max_classrooms=max_classrooms, max_new_teachers=max_new_teachers,
                        redeploy=bool(redeploy), commit_classrooms=bool(commit_classrooms),
                        overrides=overrides, states=tuple(sorted(states)) if states else None,
                        repair_budget_ngn_million=float(repair_budget_ngn_million or 0.0))
    try:
        res = run_scenario(inp)
    except ValueError as e:
        raise ToolError(str(e)) from e
    return _scenario_payload(res, int(top_n))


def compare_scenarios(ctx: ToolContext, scenario_ids: list[str]) -> dict:
    rows = []
    for sid in scenario_ids:
        try:
            r = get_scenario(sid)
        except KeyError as e:
            raise ToolError(str(e)) from e
        m = r.metrics
        rows.append(_clean({"scenario_id": sid, "budget_ngn_million": r.inputs.budget_ngn_million,
                            "new_teachers": m["new_teachers"], "new_classrooms": m["new_classrooms"],
                            "teachers_redeployed": m["teachers_redeployed"], "places_created": m["places_created"],
                            "expected_enrolment_base": m["expected_enrolment"]["base"],
                            "learners_to_target": m["learners_to_target"], "ltr_after": m["ltr_after"],
                            "cost_total": m["cost_total"], "cost_per_place": m["cost_per_place"],
                            "waste_avoided": m["waste_avoided"]}))
    first = rows[0]
    for r in rows[1:]:
        r["change_vs_first"] = _clean({k: (r[k] - first[k]) if isinstance(r[k], (int, float)) and
                                       isinstance(first[k], (int, float)) else None
                                       for k in ("new_teachers", "new_classrooms", "places_created",
                                                 "expected_enrolment_base", "learners_to_target", "cost_total")})
    return {"scenarios": rows, "reminder": "Scenarios under stated assumptions. Costs in NGN million. "
            "change_vs_first gives each scenario's difference from the first one listed."}


def compare_to_baselines(ctx: ToolContext, scenario_id: str) -> dict:
    try:
        res = get_scenario(scenario_id)
    except KeyError as e:
        raise ToolError(str(e)) from e
    cmp = baseline_comparison(res)
    k = cmp.iloc[0]
    cmp["klasora_extra_places"] = k["places_created"] - cmp["places_created"]
    cmp["klasora_extra_learners_to_target"] = k["learners_to_target"] - cmp["learners_to_target"]
    return {"scenario_id": scenario_id,
            "comparison": [_clean(r) for r in cmp.to_dict(orient="records")],
            "how_to_read": "klasora_extra_* = how many more Klasora achieves than that strategy. The 'No new "
                           "resources' row is what existing spare capacity could absorb anyway.",
            "basis": "Each strategy gets the same number of new teachers and classrooms as Klasora; baselines do "
                     "not redeploy. All are scored by the same rules."}


def plan_sustainability_rollout(ctx: ToolContext, budget_ngn: float = 1.5e9, books_per_learner: float = 3,
                                reuse_cycles: float = 3, cost_per_book_ngn: float = 1_500, top_n: int = 10,
                                weight_dropout: float = 1.0, weight_pressure: float = 1.0, weight_volume: float = 1.0,
                                weight_flood: float = 0.0, curriculum_budget_ngn: float = 0.0) -> dict:
    r = Rollout(budget_ngn=float(budget_ngn), books_per_learner=books_per_learner, reuse_cycles=reuse_cycles,
                cost_per_book_ngn=cost_per_book_ngn, top_n=int(top_n), w_dropout=weight_dropout,
                w_pressure=weight_pressure, w_volume=weight_volume, w_flood=weight_flood)
    try:
        t, m = rollout(r)
    except ValueError as e:
        raise ToolError(str(e)) from e
    extra = {}
    if curriculum_budget_ngn and curriculum_budget_ngn > 0:
        ct, cm = curriculum_rollout(Curriculum(budget_ngn=float(curriculum_budget_ngn)), r)
        extra = {"curriculum": {
            "assumptions": _clean(cm["assumptions"]), "targeted_top_n": _clean(cm["targeted"]),
            "spread_evenly": _clean(cm["even"]),
            "classes_by_state": _records(ct[ct["classes_targeted"] > 0], ["unit_name", "classes_targeted"]),
            "how_to_read": "classes_equipped = curriculum budget / (kit cost + teacher training cost); one teacher "
                           "trained per class; learner_years = classes x learners per kit x years a kit stays in use. "
                           "Costs in NAIRA. Kit price, training cost, class size and kit life are ASSUMPTIONS."}}
    return {
        **extra,
        "inputs": _clean(r.__dict__),
        "ranking": _records(t.head(max(int(top_n), 10)), ["unit_name", "score", "pts_dropout", "pts_pressure",
                                                          "pts_volume", "pts_flood", "pry_gpi", "jss_gpi",
                                                          "learners_targeted", "learners_even"]),
        "targeted_top_n": _clean(m["targeted"]), "spread_evenly": _clean(m["even"]),
        "targeting_gain_pct": None if m["targeting_gain"] is None else round(m["targeting_gain"] * 100, 1),
        "how_to_read": "score 0-100 = weighted mean of component scores; pts_* = points each component adds. "
                       "learners_reached = first cycle; textbooks_not_printed = learners x books per learner x "
                       "(reuse cycles - 1); cost_avoided_ngn and paper_avoided_tonnes follow from it. Costs in NAIRA "
                       "(not millions). All rollout inputs are ASSUMPTIONS (no official textbook price or weight).",
    }


def retention_risk_ranking(ctx: ToolContext, top_n: int = 10) -> dict:
    s = load_units("state")
    idx, comp = retention_risk(s)
    t = s[["unit_name", "primary_completion_pct", "jss_completion_pct", "completion_drop_pp", "jss_oos_rate_pct",
           "pry_gpi", "jss_gpi"]].copy()
    t["retention_risk_0_100"] = idx * 100
    for c in comp:
        t[f"pct_{c}"] = comp[c]
    t = t.sort_values("retention_risk_0_100", ascending=False).head(int(top_n))
    return {"rows": _records(t, list(t.columns)), "components": RETENTION,
            "national": {"primary_completion_pct": 73, "jss_completion_pct": 68, "senior_secondary_completion_pct": 54,
                         "source": "MICS 2021 (UNICEF Education Fact Sheets 2023, p.8)"},
            "scale": "retention_risk_0_100 runs from 0 (lowest risk) to 100 (highest risk)",
            "how_to_read": "Index = mean percentile rank across the 37 states of the listed components. Completion "
                           "rates are for different age cohorts, so the primary→JSS 'retention' is a PROXY."}


def global_benchmark(ctx: ToolContext, country: str, peer_group: str = "Sub-Saharan Africa",
                     indicators: list[str] | None = None) -> dict:
    inds = indicators or ["lays", "no_formal_2020", "pri_ner", "pri_gpi", "sec_ner", "oos_female_share"]
    try:
        rows = [gl_benchmark(country, peer_group, i) for i in inds]
    except KeyError as e:
        raise ToolError(str(e)) from e
    return {"benchmarks": [_clean(r) for r in rows], "source": "Provided Education Track datasets (OWID compilations "
            "of UIS/World Bank data); peer membership from the World Bank country classification.",
            "how_to_read": "quality: reported | sparse (latest year before 2015) | carried_forward (same value as the "
                           "previous year) | missing (not in the provided file; never imputed)."}


def explain_assumptions(ctx: ToolContext) -> dict:
    return {
        "parameters": [{"key": p.key, "label": p.label, "value": p.value, "unit": p.unit, "status": p.status,
                        "range": [p.low, p.high], "note": p.note} for p in PARAMS.values()],
        "status_meaning": {"SOURCED": "cited source", "TO_VERIFY": "citation being checked",
                           "ASSUMPTION": "team modelling choice", "PLACEHOLDER": "temporary, not sourced"},
        "metric_definitions": METRIC_DEFINITIONS,
        "data": _data_provenance(load_units(ctx.level)),
        "presets": {k: {"label": p.label, "max_classrooms": p.max_classrooms, "max_new_teachers": p.max_new_teachers,
                        "sources": list(p.source_ids)} for k, p in PRESETS.items()},
    }


_DISPATCH = {
    "get_gap_summary": get_gap_summary,
    "get_unit_profile": get_unit_profile,
    "run_scenario": run_scenario_tool,
    "compare_scenarios": compare_scenarios,
    "compare_to_baselines": compare_to_baselines,
    "plan_sustainability_rollout": plan_sustainability_rollout,
    "retention_risk_ranking": retention_risk_ranking,
    "global_benchmark": global_benchmark,
    "explain_assumptions": explain_assumptions,
}


def execute_tool(name: str, tool_input: dict, ctx: ToolContext) -> dict:
    """Run a tool. Raises ToolError for bad input (caller returns it as is_error)."""
    if name not in _DISPATCH:
        raise ToolError(f"Unknown tool '{name}'.")
    allowed = set(next(t for t in TOOL_DEFINITIONS if t["name"] == name)["input_schema"].get("properties", {}))
    extra = set(tool_input) - allowed
    if extra:
        raise ToolError(f"Unexpected arguments for {name}: {sorted(extra)}")
    try:
        return _DISPATCH[name](ctx, **tool_input)
    except TypeError as e:
        raise ToolError(f"Bad arguments for {name}: {e}") from e

