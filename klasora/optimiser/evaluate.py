"""Given FIXED resource allocations per unit, compute the best use of them.

Used for Klasora's own (rounded) solution and for every baseline, so all strategies are scored
by exactly the same rules. Per unit the problem is:

    maximise  w*y + mu*tau_t*u
    s.t.      y/tau_t + u <= teacher_capacity        (new + net redeployed + surplus teachers)
              y <= min(oos, tau_c*(new classrooms + surplus classrooms))
              u <= overcrowding_teacher_gap

Each teacher is worth w*tau_t children if spent on new places and mu*tau_t on overcrowding
relief, so the higher-value use is filled first (a greedy fill is optimal for this per-unit LP).
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def evaluate_allocation(gaps: pd.DataFrame, new_teachers: np.ndarray, new_classrooms: np.ndarray,
                        net_redeployed: np.ndarray, tau_t: float, tau_c: float, mu: float,
                        repaired_classrooms: np.ndarray | None = None) -> pd.DataFrame:
    df = gaps[["unit_id", "unit_name", "state_name", "zone", "learners", "teachers", "classrooms",
               "oos", "weight", "overcrowding_teacher_gap", "teacher_surplus", "classroom_surplus",
               "is_modelled"]].copy()
    df["new_teachers"] = np.asarray(new_teachers, dtype=float)
    df["new_classrooms"] = np.asarray(new_classrooms, dtype=float)
    df["net_redeployed"] = np.asarray(net_redeployed, dtype=float)

    cap = np.maximum(0.0, df["new_teachers"] + df["net_redeployed"] + df["teacher_surplus"])
    seat_cap = tau_c * (df["new_classrooms"] + df["classroom_surplus"])
    y_max = np.minimum(df["oos"], seat_cap)
    E = df["overcrowding_teacher_gap"]

    y_first = df["weight"] >= mu
    # Branch A: places first, then overcrowding
    yA = np.floor(np.minimum(y_max, tau_t * cap))
    uA = np.minimum(E, np.maximum(0.0, cap - yA / tau_t))
    # Branch B: overcrowding first, then places
    uB = np.minimum(E, cap)
    yB = np.floor(np.minimum(y_max, tau_t * np.maximum(0.0, cap - uB)))

    df["places"] = np.where(y_first, yA, yB)
    df["overcrowding_teachers_used"] = np.where(y_first, uA, uB)
    df["learners_to_target"] = tau_t * df["overcrowding_teachers_used"]
    df["idle_seats_used"] = np.minimum(df["places"], tau_c * df["classroom_surplus"])

    teachers_after = df["teachers"] + df["new_teachers"] + df["net_redeployed"]
    # Repairs: pupils in a repaired classroom are moved out of a classroom in bad condition (no new seats)
    df["repaired_classrooms"] = 0.0 if repaired_classrooms is None else np.asarray(repaired_classrooms, dtype=float)
    per_room = df["learners"] / df["classrooms"].replace(0, np.nan)
    df["learners_made_safe"] = (df["repaired_classrooms"] * per_room).fillna(0.0)
    if "learners_in_bad" in gaps:
        df["learners_made_safe"] = np.minimum(df["learners_made_safe"], gaps["learners_in_bad"].to_numpy())

    df["ltr_before"] = df["learners"] / df["teachers"].replace(0, np.nan)
    df["ltr_after"] = (df["learners"] + df["places"]) / teachers_after.replace(0, np.nan)
    return df
