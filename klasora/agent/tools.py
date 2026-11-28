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
from klasora.sustainability import SustainInput, allocate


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
        "name": "plan_sustainability_kits",
        "description": (
            "Rank states for sustainability curricula and reusable learning materials (flood exposure, learning gap, "
            "materials gap) and allocate a budget for reusable class kits. Returns the ranking, kits per state, "
            "learners reached, single-use books avoided and the gain over untargeted spreading. Costs in NGN million."),
        "input_schema": {
            "type": "object",
            "properties": {
                "budget_ngn_million": {"type": "number", "minimum": 0},
                "weight_flood": {"type": "number", "minimum": 0, "maximum": 2},
                "weight_learning": {"type": "number", "minimum": 0, "maximum": 2},
                "weight_materials": {"type": "number", "minimum": 0, "maximum": 2},
                "max_coverage": {"type": "number", "minimum": 0.05, "maximum": 1,
                                 "description": "Max share of a state's JSS classes that get a kit (default 0.5)."},
                "top_n": {"type": "integer", "minimum": 1, "maximum": 37},
            },
            "required": ["budget_ngn_million"],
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


STATE_ONLY_COLS = ["reading_total_pct", "jss_completion_pct", "primary_completion_pct", "completion_drop_pp",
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
                                  "classrooms", "oos", "is_modelled"]),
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


def _scenario_payload(res, top_n: int) -> dict:
    a = res.allocation.copy()
    a["impact"] = a["places"] + a["learners_to_target"]
    top = a[(a["new_teachers"] > 0) | (a["new_classrooms"] > 0) | (a["net_redeployed"] != 0)]
    top = top.sort_values("impact", ascending=False).head(top_n)
    return {
        "scenario_id": res.scenario_id,
        "inputs": _clean(res.inputs.as_dict()),
        "metrics": _clean(res.metrics),
        "top_allocations": _records(top, ["unit_id", "unit_name", "state_name", "new_teachers", "new_classrooms",
                                          "net_redeployed", "places", "learners_to_target", "ltr_before",
                                          "ltr_after", "is_modelled"]),
        "units_receiving_resources": res.metrics["units_receiving_resources"],
        "redeployment_flows": _named_flows(res, top_n),
        "notes": res.notes,
        "assumptions_used": [{"key": p["key"], "value": p["value"], "unit": p["unit"], "status": p["status"]}
                             for p in res.assumptions_used()],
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
                      uptake: float | None = None, horizon_years: float | None = None, top_n: int = 10) -> dict:
    if preset:
        if preset not in PRESETS:
            raise ToolError(f"Unknown preset '{preset}'.")
        p = PRESETS[preset]
        max_classrooms = p.max_classrooms if max_classrooms is None else max_classrooms
        max_new_teachers = p.max_new_teachers if max_new_teachers is None else max_new_teachers
        commit_classrooms = p.commit_classrooms if commit_classrooms is None else commit_classrooms
    overrides = {k: v for k, v in {"quality_weight": quality_weight, "equity_weight": equity_weight,
                                   "uptake": uptake, "horizon_years": horizon_years}.items() if v is not None}
    inp = ScenarioInput(level=ctx.level, budget_ngn_million=float(budget_ngn_million),
                        max_classrooms=max_classrooms, max_new_teachers=max_new_teachers,
                        redeploy=bool(redeploy), commit_classrooms=bool(commit_classrooms),
                        overrides=overrides)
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


def plan_sustainability_kits(ctx: ToolContext, budget_ngn_million: float, weight_flood: float = 1.0,
                             weight_learning: float = 1.0, weight_materials: float = 1.0, max_coverage: float = 0.5,
                             top_n: int = 10) -> dict:
    try:
        t, m = allocate(SustainInput(float(budget_ngn_million), weight_flood, weight_learning, weight_materials,
                                     max_coverage))
    except ValueError as e:
        raise ToolError(str(e)) from e
    uplift = (m["priority_weighted_reach"] / m["priority_weighted_reach_proportional"] - 1
              if m["priority_weighted_reach_proportional"] else None)
    return {
        "ranking": _records(t.head(int(top_n)), ["unit_name", "priority", "c_climate", "c_learning", "c_materials",
                                                 "high_risk_lgas_n", "lgas_n", "reading_total_pct", "kits",
                                                 "learners_reached"]),
        "inputs": _clean({"budget_ngn_million": budget_ngn_million, "weight_flood": weight_flood,
                          "weight_learning": weight_learning, "weight_materials": weight_materials,
                          "max_coverage": max_coverage}),
        "metrics": _clean({**m, "targeting_gain_vs_proportional_pct": None if uplift is None else uplift * 100}),
        "assumptions_used": [{"key": k, "value": PARAMS[k].value, "unit": PARAMS[k].unit, "status": PARAMS[k].status}
                             for k in ("kit_cost", "kit_learners", "kit_reuse_years")],
        "how_to_read": "c_climate = share of LGAs at high flood risk (NIHSA 2026); c_learning = share of children "
                       "7-14 without foundational reading (MICS 2021); c_materials = share of JSS learners without a "
                       "Basic Science textbook (UBEC 2022). priority = weighted mean. Kits fill highest-priority states "
                       "first up to max_coverage. single_use_books_avoided = kits x learners per kit x (reuse years-1).",
    }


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
    "plan_sustainability_kits": plan_sustainability_kits,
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

