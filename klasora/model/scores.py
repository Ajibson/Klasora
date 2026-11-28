"""Transparent composite scores over the 37 states. Each component is the state's percentile rank (0-1) among states
on a published or derived indicator; a score is the (weighted) mean of its components. No hidden weights.

Gender gap = mean of |1 - girls÷boys| for public primary and JSS enrolment (UBEC 2022 T1.4). Disparity in either
direction counts (some southern states enrol more girls than boys at JSS).
"""

from __future__ import annotations

import pandas as pd

STRESS = {"ltr": "Learners per teacher", "lcr": "Learners per classroom", "oos_rate": "Out-of-school rate",
          "gender_gap": "Gender gap"}
RETENTION = {"completion_drop_pp": "Primary→JSS completion drop", "jss_oos_rate_pct": "JSS out-of-school rate",
             "gender_gap": "Gender gap", "oos_rate": "Primary out-of-school density", "ltr": "Learners per teacher"}
SUSTAIN = {
    "dropout": ("Dropout risk", {"completion_drop_pp": "Completion drop", "jss_oos_rate_pct": "JSS out-of-school rate",
                                 "gender_gap": "Gender gap"}),
    "pressure": ("Resource pressure", {"ltr": "Learners per teacher", "lcr": "Learners per classroom",
                                       "textbook_gap": "Learners without a Basic Science textbook"}),
    "volume": ("Learner volume", {"basic_enrol": "Public primary + JSS learners"}),
    "flood": ("Flood exposure (optional)", {"flood_high_risk_lga_share": "Share of LGAs at high flood risk"}),
}


def add_derived(s: pd.DataFrame) -> pd.DataFrame:
    s = s.copy()
    s["ltr"] = s["learners"] / s["teachers"]
    s["lcr"] = s["learners"] / s["classrooms"]
    s["oos_rate"] = s["oos"] / s["primary_age_pop"]
    s["gender_gap"] = ((1 - s["pry_gpi"]).abs() + (1 - s["jss_gpi"]).abs()) / 2
    s["textbook_gap"] = (1 - s["jss_basic_sci_books_per_learner"]).clip(0, 1)
    s["basic_enrol"] = s["learners"] + s["jss_enrol"]
    return s


def _pct(s: pd.DataFrame, cols) -> pd.DataFrame:
    return s[list(cols)].rank(pct=True)


def stress_score(s: pd.DataFrame) -> pd.Series:
    """0-1: mean percentile of learners/teacher, learners/classroom, OOS rate and gender gap."""
    return _pct(add_derived(s), STRESS).mean(axis=1)


def retention_risk(s: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame]:
    """0-1 index and its component percentiles."""
    comp = _pct(add_derived(s), RETENTION)
    return comp.mean(axis=1), comp


def sustainability_score(s: pd.DataFrame, weights: dict[str, float] | None = None) -> tuple[pd.Series, pd.DataFrame]:
    """0-100 targeting score = weighted mean of component scores (each the mean percentile of its inputs).
    Learner volume is scaled to the largest state rather than ranked, so size matters proportionally."""
    w = {"dropout": 1.0, "pressure": 1.0, "volume": 1.0, "flood": 0.0, **(weights or {})}
    d = add_derived(s)
    comps = pd.DataFrame(index=d.index)
    for key, (_, inputs) in SUSTAIN.items():
        if key == "volume":
            comps[key] = d["basic_enrol"] / d["basic_enrol"].max()
        else:
            comps[key] = _pct(d, inputs).mean(axis=1)
    total = sum(w.values())
    if total <= 0:
        raise ValueError("At least one component weight must be above zero.")
    score = sum(w[k] * comps[k] for k in comps) / total * 100
    return score, comps
