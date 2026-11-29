"""Scenario runner: the single entry point used by the app, notebooks and agent tools."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field

import pandas as pd

from klasora.config import with_overrides
from klasora.data import load_units
from klasora.impact.metrics import compute_metrics
from klasora.model.condition import with_condition
from klasora.model.gaps import compute_gaps
from klasora.optimiser import baselines
from klasora.optimiser.evaluate import evaluate_allocation
from klasora.optimiser.lp import solve_allocation


@dataclass(frozen=True)
class ScenarioInput:
    level: str = "state"
    budget_ngn_million: float = 100_000.0
    max_classrooms: int | None = None
    max_new_teachers: int | None = None
    redeploy: bool = False
    commit_classrooms: bool = False  # build exactly max_classrooms (policy commitment); optimiser picks where
    overrides: dict = field(default_factory=dict)
    state: str | None = None  # optional scope: only units in this state (e.g. one state's LGAs)
    states: tuple | None = None  # optional scope: only these states (state/JSS level) or their LGAs
    # "Repair before build": part of the budget reserved for repairing classrooms in bad condition (NGN million)
    repair_budget_ngn_million: float = 0.0

    def as_dict(self) -> dict:
        """Inputs as a dict; optional fields are omitted when unset so IDs of earlier scenarios stay stable."""
        d = asdict(self)
        for k in ("state", "states"):
            if d.get(k) is None:
                d.pop(k, None)
        if not d.get("repair_budget_ngn_million"):
            d.pop("repair_budget_ngn_million", None)
        return d

    def scenario_id(self) -> str:
        blob = json.dumps(self.as_dict(), sort_keys=True, default=str)
        return "sc_" + hashlib.sha256(blob.encode()).hexdigest()[:10]


@dataclass
class ScenarioResult:
    scenario_id: str
    inputs: ScenarioInput
    allocation: pd.DataFrame
    flows: pd.DataFrame
    metrics: dict
    params: dict
    notes: list[str]
    solver_status: str
    mip_gap: float | None

    def assumptions_used(self) -> list[dict]:
        return [{"key": p.key, "label": p.label, "value": p.value, "unit": p.unit, "status": p.status,
                 "note": p.note} for p in self.params.values()]


_REGISTRY: dict[str, ScenarioResult] = {}
_VERSIONS: dict[str, int] = {}  # data-file version each cached result was computed from


def _data_version(level: str) -> int:
    from klasora.data import DATASETS
    p = DATASETS.get(level)
    return p.stat().st_mtime_ns if p is not None and p.exists() else 0


def scoped_units(inp: ScenarioInput) -> pd.DataFrame:
    """Units for a scenario: the whole level, or only one state's units when `inp.state` is set."""
    units = load_units(inp.level)
    if inp.state:
        units = units[units["state_name"] == inp.state]
        if units.empty:
            raise ValueError(f"No units for state '{inp.state}' at level '{inp.level}'.")
    if inp.states:
        unknown = set(inp.states) - set(units["state_name"])
        if unknown:
            raise ValueError(f"Unknown state(s): {sorted(unknown)}")
        units = units[units["state_name"].isin(inp.states)]
    return units


def run_scenario(inp: ScenarioInput, units: pd.DataFrame | None = None) -> ScenarioResult:
    sid = inp.scenario_id()
    version = _data_version(inp.level)
    if units is None and sid in _REGISTRY and _VERSIONS.get(sid) == version:
        return _REGISTRY[sid]

    from klasora.countries import country_of, country_params
    params = with_overrides(inp.overrides, base=country_params(inp.level))
    pv = {k: v.value for k, v in params.items()}
    units = scoped_units(inp) if units is None else units
    rb = float(inp.repair_budget_ngn_million or 0.0)
    if rb > 0 and country_of(inp.level) != "NG":
        raise ValueError("Classroom condition by area is only loaded for Nigeria, so repairs can't be planned here.")
    if rb > 0:
        units = with_condition(units, inp.level)
    gaps = compute_gaps(units, params)
    notes: list[str] = []
    if rb > 0 and inp.level == "lga":
        notes.append("LGA counts of classrooms in bad condition are modelled from each state's published share.")

    redeploy = inp.redeploy
    if redeploy and inp.level in ("state", "jss", "tz_region"):
        redeploy = False
        notes.append("Redeployment is only modelled within a state, so it is disabled at state level.")
    if redeploy and gaps["is_modelled"].any():
        notes.append("Redeployment results rest on modelled LGA teacher counts and are illustrative.")

    lp = solve_allocation(
        gaps, budget=inp.budget_ngn_million, max_classrooms=inp.max_classrooms,
        max_new_teachers=inp.max_new_teachers, redeploy=redeploy, tau_t=pv["target_ltr"],
        tau_c=pv["target_lcr"], mu=pv["quality_weight"], horizon=pv["horizon_years"],
        cost_c=pv["cost_classroom"], cost_t_year=pv["cost_teacher_year"], cost_r=pv["cost_redeploy"],
        max_redeploy_share=pv["max_redeploy_share"], commit_classrooms=inp.commit_classrooms,
        repair_budget=rb, cost_repair=pv["cost_repair"],
        repairable=gaps["classrooms_bad"].to_numpy() if rb > 0 else None,
        repair_value=((gaps["learners"] / gaps["classrooms"].replace(0, float("nan"))).fillna(0.0)
                      * gaps["weight"]).to_numpy() if rb > 0 else None)

    alloc = evaluate_allocation(gaps, lp.new_teachers, lp.new_classrooms, lp.net_redeployed,
                                pv["target_ltr"], pv["target_lcr"], pv["quality_weight"],
                                repaired_classrooms=lp.repaired_classrooms)
    moved = float(lp.flows["teachers"].sum()) if len(lp.flows) else 0.0
    metrics = compute_metrics(alloc, params, moved)

    if metrics["new_classrooms"] > 0:
        seats = pv["target_lcr"] * metrics["new_classrooms"]
        if metrics["places_created"] < 0.5 * seats:
            notes.append(f"Only {metrics['places_created']:,.0f} of {seats:,.0f} new classroom seats are filled: "
                         "there are not enough teachers to staff them. Buildings without teachers reach few children.")
    placeholders = [p.label for p in params.values() if p.status == "PLACEHOLDER"]
    if placeholders:
        notes.append("PLACEHOLDER parameters in use (not yet sourced): " + ", ".join(placeholders))

    result = ScenarioResult(sid, inp, alloc, lp.flows, metrics, params, notes, lp.status, lp.mip_gap)
    _REGISTRY[sid] = result
    _VERSIONS[sid] = version
    return result


def get_scenario(scenario_id: str) -> ScenarioResult:
    if scenario_id not in _REGISTRY:
        raise KeyError(f"Unknown scenario_id {scenario_id}; run it first.")
    return _REGISTRY[scenario_id]


def baseline_comparison(res: ScenarioResult, units: pd.DataFrame | None = None) -> pd.DataFrame:
    """Score Klasora against naive strategies given the same totals of new teachers and classrooms."""
    pv = {k: v.value for k, v in res.params.items()}
    units = scoped_units(res.inputs) if units is None else units
    gaps = compute_gaps(units, res.params)
    T = int(res.metrics["new_teachers"])
    C = int(res.metrics["new_classrooms"])
    rows = [{"strategy": "Klasora (optimised)", **_summ(res.metrics)}]
    zeros = [0.0] * len(gaps)
    for name, (t, c) in {
        "No new resources (existing spare capacity only)": (zeros, zeros),
        "Proportional to population": baselines.proportional(gaps, T, C),
        "Greedy: biggest need first": baselines.greedy_need(gaps, T, C, pv["target_ltr"], pv["target_lcr"]),
    }.items():
        alloc = evaluate_allocation(gaps, t, c, [0.0] * len(gaps), pv["target_ltr"], pv["target_lcr"],
                                    pv["quality_weight"])
        rows.append({"strategy": name, **_summ(compute_metrics(alloc, res.params, 0.0))})
    return pd.DataFrame(rows)


def _summ(m: dict) -> dict:
    return {"places_created": m["places_created"], "expected_enrolment": m["expected_enrolment"]["base"],
            "learners_to_target": m["learners_to_target"], "ltr_after": m["ltr_after"],
            "cost_total": m["cost_total"], "cost_per_place": m["cost_per_place"]}
