"""Derived gap and surplus quantities (PLAN.md §d). Pure functions of the unit table + params."""

from __future__ import annotations

import numpy as np
import pandas as pd

from klasora.config import Param


def compute_gaps(units: pd.DataFrame, params: dict[str, Param]) -> pd.DataFrame:
    tau_t = params["target_ltr"].value
    tau_c = params["target_lcr"].value
    lam = params["equity_weight"].value

    df = units.copy()
    L, T, C, O = df["learners"], df["teachers"], df["classrooms"], df["oos"]

    df["ltr"] = np.where(T > 0, L / T.replace(0, np.nan), np.nan)
    df["lcr"] = np.where(C > 0, L / C.replace(0, np.nan), np.nan)
    # Teachers needed to bring CURRENT learners to the target ratio
    df["overcrowding_teacher_gap"] = np.maximum(0.0, L / tau_t - T)
    # Teachers above what current learners need at the target ratio
    df["teacher_surplus"] = np.maximum(0.0, T - L / tau_t)
    df["classroom_surplus"] = np.maximum(0.0, C - L / tau_c)
    # Full gaps if every out-of-school child enrolled
    df["teacher_gap_full"] = np.maximum(0.0, (L + O) / tau_t - T)
    df["classroom_gap_full"] = np.maximum(0.0, (L + O) / tau_c - C)
    df["oos_rate"] = np.where(df["primary_age_pop"] > 0, O / df["primary_age_pop"], np.nan)
    gamma = params["learning_weight"].value if "learning_weight" in params else 0.0
    learning_gap = df["learning_gap"].fillna(0.0) if "learning_gap" in df else 0.0
    rho = params["retention_weight"].value if "retention_weight" in params else 0.0
    retention = df["retention_risk"].fillna(0.0) if "retention_risk" in df else 0.0
    df["weight"] = 1.0 + lam * (1.0 - df["access_score"]) + gamma * learning_gap + rho * retention
    return df


def national_summary(gaps: pd.DataFrame) -> dict[str, float]:
    L, T, C = gaps["learners"].sum(), gaps["teachers"].sum(), gaps["classrooms"].sum()
    return {
        "units": int(len(gaps)),
        "learners": float(L),
        "teachers": float(T),
        "classrooms": float(C),
        "oos": float(gaps["oos"].sum()),
        "ltr": float(L / T) if T else float("nan"),
        "lcr": float(L / C) if C else float("nan"),
        "overcrowding_teacher_gap": float(gaps["overcrowding_teacher_gap"].sum()),
        "teacher_surplus": float(gaps["teacher_surplus"].sum()),
        "classroom_surplus": float(gaps["classroom_surplus"].sum()),
        "teacher_gap_full": float(gaps["teacher_gap_full"].sum()),
        "classroom_gap_full": float(gaps["classroom_gap_full"].sum()),
    }
