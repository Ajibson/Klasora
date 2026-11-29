"""Impact metrics (PLAN.md §f). Every figure shown in the app or deck is produced here.

Costs are in NGN million, matching klasora.config.
"""

from __future__ import annotations

import pandas as pd

METRIC_DEFINITIONS = {
    "places_created": "Σ places filled by out-of-school children (optimiser output; a supply-side measure)",
    "expected_enrolment": "uptake × places_created (low/base/high uptake)",
    "learners_to_target": "target_ltr × teachers assigned to relieve existing overcrowding",
    "ltr_before": "Σ learners / Σ teachers",
    "ltr_after": "(Σ learners + places_created) / (Σ teachers + new teachers)",
    "teachers_redeployed": "Σ teachers moved between units within the same state (modelled LGA layer only)",
    "idle_seats_used": "Σ min(places, target_lcr × classroom surplus)",
    "cost_capital": "cost_classroom × new classrooms",
    "cost_recurring": "horizon_years × cost_teacher_year × new teachers",
    "cost_redeploy": "cost_redeploy × teachers redeployed",
    "classrooms_repaired": "Σ classrooms in bad condition repaired (from the reserved repair budget)",
    "learners_made_safe": "Σ repaired × learners per classroom (pupils moved out of classrooms in bad condition)",
    "cost_repair": "cost_repair × classrooms repaired",
    "replacement_cost_avoided": "classrooms repaired × (cost_classroom − cost_repair): a classroom left to decay "
                                "must eventually be rebuilt at full cost",
    "cost_per_place": "(total cost − repair cost) / places_created (repairs add no places)",
    "cost_per_expected_child": "(total cost − repair cost) / expected_enrolment (base uptake)",
    "waste_avoided": "teachers_redeployed × (horizon × cost_teacher_year − cost_redeploy) "
                     "+ (idle_seats_used / target_lcr) × cost_classroom + replacement_cost_avoided",
}


def compute_metrics(alloc: pd.DataFrame, params: dict, teachers_redeployed: float) -> dict:
    p = {k: v.value for k, v in params.items()}
    places = float(alloc["places"].sum())
    new_t = float(alloc["new_teachers"].sum())
    new_c = float(alloc["new_classrooms"].sum())
    L = float(alloc["learners"].sum())
    T = float(alloc["teachers"].sum())
    idle_seats = float(alloc["idle_seats_used"].sum())
    repaired = float(alloc["repaired_classrooms"].sum()) if "repaired_classrooms" in alloc else 0.0
    made_safe = float(alloc["learners_made_safe"].sum()) if "learners_made_safe" in alloc else 0.0

    cost_capital = p["cost_classroom"] * new_c
    cost_recurring = p["horizon_years"] * p["cost_teacher_year"] * new_t
    cost_redeploy = p["cost_redeploy"] * teachers_redeployed
    cost_repair = p.get("cost_repair", 0.0) * repaired
    replacement_avoided = repaired * max(0.0, p["cost_classroom"] - p.get("cost_repair", 0.0))
    total = cost_capital + cost_recurring + cost_redeploy + cost_repair

    up = params["uptake"]
    expected = {"low": (up.low or up.value) * places, "base": up.value * places, "high": (up.high or up.value) * places}

    waste_avoided = (teachers_redeployed * (p["horizon_years"] * p["cost_teacher_year"] - p["cost_redeploy"])
                     + idle_seats / p["target_lcr"] * p["cost_classroom"] + replacement_avoided)

    return {
        "places_created": places,
        "expected_enrolment": expected,
        "learners_to_target": float(alloc["learners_to_target"].sum()),
        "new_teachers": new_t,
        "new_classrooms": new_c,
        "teachers_redeployed": float(teachers_redeployed),
        "idle_seats_used": idle_seats,
        "ltr_before": L / T if T else float("nan"),
        "ltr_after": (L + places) / (T + new_t) if (T + new_t) else float("nan"),
        "cost_capital": cost_capital,
        "cost_recurring": cost_recurring,
        "cost_redeploy": cost_redeploy,
        "classrooms_repaired": repaired,
        "learners_made_safe": made_safe,
        "cost_repair": cost_repair,
        "replacement_cost_avoided": replacement_avoided,
        "cost_total": total,
        "cost_per_place": (total - cost_repair) / places if places else None,  # repairs add no places
        "cost_per_expected_child": (total - cost_repair) / expected["base"] if expected["base"] else None,
        "waste_avoided": max(0.0, waste_avoided),
        "units_receiving_resources": int(((alloc["new_teachers"] > 0) | (alloc["new_classrooms"] > 0)
                                          | (alloc["net_redeployed"] > 0)).sum()),
    }
