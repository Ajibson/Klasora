"""Where can sustainability curricula and reusable learning materials do the most good? (Track objective, SDG 12)

Per state, three published components are scaled to 0-1:
  climate    share of the state's LGAs at HIGH flood risk (NIHSA 2026 Annual Flood Outlook)
  learning   share of children aged 7-14 WITHOUT foundational reading skills (MICS 2021)
  materials  share of JSS learners without a Basic Science & Technology textbook (UBEC 2022: books / learners)
priority = weighted mean of the components (weights are policy choices, exposed as sliders).

A budget then buys reusable class kits (climate/resource-use readers + teacher guide, delivered through Basic
Science & Technology and Social Studies, the JSS subjects that carry environmental education). Each kit serves one
class. Kits go to states in priority order up to a coverage ceiling: for a single budget constraint and a value
per kit proportional to priority, this greedy fill is the exact optimum (fractional knapsack).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import pandas as pd

from klasora.config import with_overrides
from klasora.data import load_units

COMPONENTS = {
    "climate": ("Flood exposure", "flood_high_risk_lga_share", "Share of LGAs at high flood risk (NIHSA 2026)"),
    "learning": ("Learning gap", "learning_gap", "Children 7-14 without foundational reading (MICS 2021)"),
    "materials": ("Materials gap", "materials_gap", "JSS learners without a Basic Science textbook (UBEC 2022)"),
}


@dataclass(frozen=True)
class SustainInput:
    budget_ngn_million: float = 2_000.0
    w_climate: float = 1.0
    w_learning: float = 1.0
    w_materials: float = 1.0
    max_coverage: float = 0.5  # max share of a state's JSS classes that get a kit
    overrides: tuple = ()      # ((param, value), ...) for kit_cost / kit_learners / kit_reuse_years


def priority_table(w_climate: float = 1.0, w_learning: float = 1.0, w_materials: float = 1.0) -> pd.DataFrame:
    s = load_units("state").copy()
    s["materials_gap"] = (1 - s["jss_basic_sci_books_per_learner"]).clip(lower=0, upper=1)
    weights = {"climate": w_climate, "learning": w_learning, "materials": w_materials}
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("At least one priority weight must be above zero.")
    for key, (_, col, _) in COMPONENTS.items():
        s[f"c_{key}"] = s[col].clip(0, 1)
    s["priority"] = sum(weights[k] * s[f"c_{k}"] for k in weights) / total
    cols = ["unit_id", "unit_name", "zone", "jss_enrol", "flood_high_risk_lga_share", "high_risk_lgas_n", "lgas_n",
            "learning_gap", "reading_total_pct", "jss_basic_sci_books_per_learner", "materials_gap",
            "c_climate", "c_learning", "c_materials", "priority"]
    return s[cols].sort_values("priority", ascending=False).reset_index(drop=True)


def allocate(inp: SustainInput) -> tuple[pd.DataFrame, dict]:
    p = {k: v.value for k, v in with_overrides(dict(inp.overrides)).items()}
    t = priority_table(inp.w_climate, inp.w_learning, inp.w_materials)
    per_kit = p["kit_learners"]
    t["classes"] = (t["jss_enrol"] / per_kit).apply(math.floor)
    t["kit_cap"] = (t["classes"] * inp.max_coverage).apply(math.floor)
    budget_kits = int(inp.budget_ngn_million // p["kit_cost"])
    left = budget_kits
    kits = []
    for cap in t["kit_cap"]:  # already sorted by priority
        k = int(min(cap, left))
        kits.append(k)
        left -= k
    t["kits"] = kits
    t["learners_reached"] = t["kits"] * per_kit
    t["weighted_reach"] = t["learners_reached"] * t["priority"]
    k_total = int(t["kits"].sum())
    reached = float(t["learners_reached"].sum())
    metrics = {
        "kits": k_total,
        "learners_reached_per_year": reached,
        "learner_years_over_kit_life": reached * p["kit_reuse_years"],
        "single_use_books_avoided": k_total * per_kit * (p["kit_reuse_years"] - 1),
        "states_reached": int((t["kits"] > 0).sum()),
        "cost_total": k_total * p["kit_cost"],
        "cost_per_learner_year": (k_total * p["kit_cost"]) / (reached * p["kit_reuse_years"]) if reached else None,
        "priority_weighted_reach": float(t["weighted_reach"].sum()),
        "budget_unspent": inp.budget_ngn_million - k_total * p["kit_cost"],
        "jss_learners_total": float(t["jss_enrol"].sum()),
    }
    # Comparator: the same kits spread in proportion to JSS enrolment (no targeting)
    share = t["jss_enrol"] / t["jss_enrol"].sum()
    prop_kits = (share * k_total).apply(math.floor)
    metrics["priority_weighted_reach_proportional"] = float((prop_kits * per_kit * t["priority"]).sum())
    return t, metrics
