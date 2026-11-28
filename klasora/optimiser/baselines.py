"""Naive allocation strategies used as comparators. Each gets the SAME totals of new teachers and
new classrooms as the Klasora solution (so equal cost) and no redeployment."""

from __future__ import annotations

import numpy as np
import pandas as pd


def _largest_remainder(total: int, shares: np.ndarray) -> np.ndarray:
    shares = np.asarray(shares, dtype=float)
    if total <= 0 or shares.sum() <= 0:
        return np.zeros_like(shares)
    raw = total * shares / shares.sum()
    out = np.floor(raw)
    rem = int(total - out.sum())
    if rem > 0:
        out[np.argsort(-(raw - out))[:rem]] += 1
    return out


def proportional(gaps: pd.DataFrame, total_teachers: int, total_classrooms: int):
    """Spread resources in proportion to primary-age population: 'everyone gets a fair share'."""
    pop = gaps["primary_age_pop"].to_numpy()
    return _largest_remainder(total_teachers, pop), _largest_remainder(total_classrooms, pop)


def greedy_need(gaps: pd.DataFrame, total_teachers: int, total_classrooms: int, tau_t: float, tau_c: float):
    """Rank units by raw need (OOS + overcrowded learners) and fill each completely before moving on."""
    g = gaps.reset_index(drop=True)
    need = g["oos"] + tau_t * g["overcrowding_teacher_gap"]
    t_left, c_left = float(total_teachers), float(total_classrooms)
    t = np.zeros(len(g))
    c = np.zeros(len(g))
    for i in np.argsort(-need.to_numpy(), kind="stable"):
        row = g.iloc[i]
        want_c = np.ceil(max(0.0, (row["oos"] - tau_c * row["classroom_surplus"]) / tau_c))
        want_t = np.ceil(max(0.0, row["oos"] / tau_t + row["overcrowding_teacher_gap"] - row["teacher_surplus"]))
        c[i] = min(want_c, c_left)
        t[i] = min(want_t, t_left)
        c_left -= c[i]
        t_left -= t[i]
        if t_left <= 0 and c_left <= 0:
            break
    return t, c
