"""Single source of truth for every model parameter.

Each parameter carries a status so the UI and docs can label it honestly:
  SOURCED      value taken from a cited source (source_id points into data/SOURCES.md)
  TO_VERIFY    believed correct, citation still being checked; shown with a warning
  ASSUMPTION   a modelling choice by the team, not a fact; user-editable
  PLACEHOLDER  temporary value so the code runs; must be replaced or removed before submission
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PROCESSED_DIR = DATA_DIR / "processed"
SYNTHETIC_DIR = DATA_DIR / "synthetic"
FIXTURES_DIR = DATA_DIR / "fixtures"
DEMO_CACHE_DIR = DATA_DIR / "demo_cache"

STATUSES = ("SOURCED", "TO_VERIFY", "ASSUMPTION", "PLACEHOLDER")


@dataclass(frozen=True)
class Param:
    key: str
    label: str
    value: float
    unit: str
    status: str
    low: float | None = None
    high: float | None = None
    source_id: str | None = None
    note: str = ""

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise ValueError(f"{self.key}: unknown status {self.status}")
        if self.status == "SOURCED" and not self.source_id:
            raise ValueError(f"{self.key}: SOURCED params need a source_id")


# --- Parameters -------------------------------------------------------------
# Cost values are PLACEHOLDERS until the data track finds citable figures.
# They exist only so the optimiser can run on fixtures; the UI flags them.
_PARAMS = [
    Param("target_ltr", "Target learners per teacher (primary)", 35, "learners/teacher",
          "SOURCED", low=30, high=40, source_id="EV_NPE_PTR",
          note="National Policy on Education 2013, s.20 (1:35). UBEC's 194,876 shortage uses the same norm."),
    Param("target_lcr", "Target learners per classroom (primary)", 35, "learners/classroom",
          "SOURCED", low=35, high=50, source_id="EV_CLASSROOM_NORM",
          note="UBE minimum standard (35), as used by the national school census portal."),
    Param("uptake", "Enrolment uptake per place created", 0.7, "share",
          "ASSUMPTION", low=0.5, high=0.9,
          note="Share of new places in high-OOS areas that are actually filled. Team assumption; varied in sensitivity analysis."),
    Param("horizon_years", "Planning horizon", 3, "years", "ASSUMPTION", low=1, high=5,
          note="Years of teacher salary counted against the budget."),
    Param("cost_classroom", "Cost per classroom built", 8.3, "NGN million",
          "ASSUMPTION", low=3.4, high=15.0,
          note="No official unit cost found. Base follows a reported UBEC 2023 budget average (≈₦8.3m per "
               "classroom, source page offline); low follows a reported ₦13.5m 4-classroom block. Unverified."),
    Param("cost_teacher_year", "Annual cost per new teacher", 1.5, "NGN million/year",
          "ASSUMPTION", low=0.84, high=2.5,
          note="No official salary scale obtained. Low = statutory minimum wage floor (₦70,000/month, 2024 "
               "Act, verified); base and high are team assumptions including employer costs."),
    Param("cost_redeploy", "One-off cost per teacher redeployed", 0.25, "NGN million",
          "ASSUMPTION", low=0.1, high=0.5, note="Relocation allowance; team assumption."),
    Param("max_redeploy_share", "Max share of surplus teachers that can move", 0.3, "share",
          "ASSUMPTION", low=0.1, high=0.5),
    Param("equity_weight", "Equity weight toward low-access areas (λ)", 0.0, "weight",
          "ASSUMPTION", low=0.0, high=2.0, note="Policy choice, not data."),
    Param("cost_repair", "Cost to repair one classroom in bad condition", 3.0, "NGN million", "ASSUMPTION",
          low=1.5, high=5.0, note="No official rehabilitation unit cost found. Team assumption set at about a third "
          "of the new-build assumption (₦8.3m); test the range. A repair makes the pupils already in that classroom safer; it adds no new seats."),
    Param("kit_cost","Cost of one reusable sustainability-learning kit", 0.2, "NGN million", "ASSUMPTION",
          low=0.12, high=0.35, note="A class set of reusable climate/resource-use readers for one class plus a "
                                    "teacher guide. No official price; team assumption."),
    Param("kit_learners", "Learners served by one kit (one class)", 40, "learners", "ASSUMPTION", low=35, high=50,
          note="One shared class set; in line with the 35-per-classroom UBE standard and actual JSS class sizes."),
    Param("kit_training_cost", "Cost to train one teacher in the sustainability curriculum", 0.05, "NGN million",
          "ASSUMPTION", low=0.02, high=0.15, note="A short cluster-based training with transport and materials; one "
          "teacher per class kit. No official figure; team assumption. SDG indicator 12.8.1 tracks teacher education."),
    Param("kit_reuse_years", "Years a reusable kit stays in use", 4, "years", "ASSUMPTION", low=3, high=5,
          note="Each year's cohort reuses the same set instead of new single-use copies."),
    Param("retention_weight", "Retention-risk weight (ρ)", 0.0, "weight", "ASSUMPTION", low=0.0, high=2.0,
          note="Extra weight on places in states with high primary→JSS retention risk (index of completion drop, "
               "JSS out-of-school, gender gap, out-of-school density, learners per teacher). Policy choice."),
    Param("learning_weight", "Learning-poverty weight (γ)", 0.0, "weight", "ASSUMPTION", low=0.0, high=2.0,
          note="Extra weight on places where fewer children have foundational reading (MICS 2021). Policy choice."),
    Param("quality_weight", "Quality weight: relieving overcrowding (μ)", 0.5, "weight",
          "ASSUMPTION", low=0.0, high=1.0, note="Policy choice, not data."),
]

PARAMS: dict[str, Param] = {p.key: p for p in _PARAMS}


def param(key: str) -> float:
    return PARAMS[key].value


def with_overrides(overrides: dict[str, float] | None, base: dict[str, Param] | None = None) -> dict[str, Param]:
    """Return a copy of PARAMS (or a country's `base` params) with user overrides applied (overridden values become
    ASSUMPTION)."""
    out = dict(base or PARAMS)
    for k, v in (overrides or {}).items():
        if k not in out:
            raise KeyError(f"Unknown parameter: {k}")
        out[k] = replace(out[k], value=float(v), status="ASSUMPTION",
                         note=f"User override (default {out[k].value}).")
    return out


# --- Scenario presets ---------------------------------------------------------
@dataclass(frozen=True)
class Preset:
    key: str
    label: str
    max_classrooms: int | None
    max_new_teachers: int | None
    description: str
    commit_classrooms: bool = False
    source_ids: tuple[str, ...] = field(default_factory=tuple)
    repair_budget_ngn_million: float = 0.0
    budget_ngn_million: float | None = None


PRESETS = {
    "retention_target": Preset(
        "retention_target", "Retention target: JSS seats where children are lost after primary",
        10_000, 20_000,
        "Junior secondary seats weighted toward states with high primary→JSS retention risk (use the JSS view).",
        commit_classrooms=False, source_ids=("UBEC_DIGEST_2022", "UNICEF_EDU_FACTSHEETS_2023")),
    "hope_edu_classrooms_only": Preset(
        "hope_edu_classrooms_only", "Hope-Edu: 13,000 classrooms, no new teachers",
        13_000, 0,
        "Classroom target alone. Shows that buildings without teachers reach few children.",
        commit_classrooms=True, source_ids=("EV_HOPE_EDU",)),
    "hope_edu_staffed": Preset(
        "hope_edu_staffed", "Hope-Edu classrooms + teachers to staff them",
        13_000, 194_876,
        "13,000 classrooms with new-teacher cap equal to the UBEC primary teacher shortage.",
        commit_classrooms=True, source_ids=("EV_HOPE_EDU", "EV_UBEC_SHORTAGE")),
    "repair_before_build": Preset(
        "repair_before_build", "Repair before build: ₦100B repairs + Hope-Edu staffed",
        13_000, 194_876,
        "Reserves ₦100B to repair classrooms in bad condition where the most pupils sit, then plans Hope-Edu's "
        "13,000 classrooms and the teachers to staff them from the rest.",
        commit_classrooms=True, source_ids=("UBEC_DIGEST_2022", "EV_HOPE_EDU", "EV_UBEC_SHORTAGE"),
        repair_budget_ngn_million=100_000.0, budget_ngn_million=600_000.0),
}
