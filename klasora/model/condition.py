"""Classroom condition: how many of each unit's classrooms are in bad condition.

Published (UBEC 2022 Digest):
  state  T3.2  public primary classrooms good / bad        (195,183 of 408,194 bad nationally)
  jss    T3.3  public JSS classrooms good / bad
Modelled:
  lga    each LGA gets its state's bad share of classrooms (largest-remainder rounding, so state totals are kept).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from klasora.data import load_units


def _largest_remainder(total: int, weights: np.ndarray) -> np.ndarray:
    w = np.clip(np.asarray(weights, dtype=float), 0, None)
    if total <= 0 or w.sum() <= 0:
        return np.zeros(len(w))
    raw = total * w / w.sum()
    out = np.floor(raw)
    rem = int(round(total - out.sum()))
    if rem > 0:
        out[np.argsort(-(raw - out))[:rem]] += 1
    return out


def bad_classrooms(units: pd.DataFrame, level: str) -> tuple[pd.Series, str]:
    """Classrooms in bad condition per unit (aligned to `units.index`) and the source label."""
    if level == "state":
        return units["classrooms_bad"].astype(float), "UBEC_DIGEST_2022:T3.2 (classrooms in bad condition)"
    state = load_units("state").set_index("unit_name")
    if level == "jss":
        return units["unit_name"].map(state["jss_classrooms_bad"]).astype(float), \
            "UBEC_DIGEST_2022:T3.3 (JSS classrooms in bad condition)"
    # LGA: share each state's bad-classroom count across its LGAs in proportion to their (modelled) classrooms
    out = pd.Series(0.0, index=units.index)
    for s, idx in units.groupby("state_name").groups.items():
        lga_c = units.loc[idx, "classrooms"].to_numpy()
        st_bad, st_c = state.loc[s, "classrooms_bad"], state.loc[s, "classrooms"]
        target = int(round(st_bad * lga_c.sum() / st_c)) if st_c else 0
        out.loc[idx] = np.minimum(_largest_remainder(target, lga_c), lga_c)
    return out, "modelled: state bad-classroom share (UBEC 2022 T3.2) applied to modelled LGA classrooms"


def with_condition(units: pd.DataFrame, level: str) -> pd.DataFrame:
    """Add `classrooms_bad` and `learners_in_bad` (learners × bad share: pupils estimated to sit in classrooms in bad
    condition, assuming they are spread evenly across a unit's classrooms). Capacity is NOT changed: classrooms in bad
    condition are in use today, so repairing them makes existing pupils safer; it creates no new seats."""
    u = units.copy()
    bad, src = bad_classrooms(u, level)
    u["classrooms_bad"] = np.minimum(bad.fillna(0.0).clip(lower=0), u["classrooms"])
    share = np.where(u["classrooms"] > 0, u["classrooms_bad"] / u["classrooms"].replace(0, np.nan), 0.0)
    u["learners_in_bad"] = u["learners"] * share
    u["classrooms_bad_source"] = src
    return u


def repair_ledger(level: str = "state", cost_classroom: float | None = None, cost_repair: float | None = None) -> dict:
    """National repair-vs-replace arithmetic for the waste story (costs in NGN million, both assumptions)."""
    from klasora.config import PARAMS
    cc = PARAMS["cost_classroom"].value if cost_classroom is None else cost_classroom
    cr = PARAMS["cost_repair"].value if cost_repair is None else cost_repair
    u = with_condition(load_units(level), level)
    bad, total = float(u["classrooms_bad"].sum()), float(u["classrooms"].sum())
    return {"classrooms_bad": bad, "classrooms_total": total, "bad_share": bad / total if total else float("nan"),
            "learners_in_bad": float(u["learners_in_bad"].sum()), "replace_cost": bad * cc, "repair_cost": bad * cr,
            "replacement_cost_avoided": bad * max(0.0, cc - cr), "cost_classroom": cc, "cost_repair": cr}


def same_money(amount: float, level: str = "state", cost_classroom: float | None = None,
               cost_repair: float | None = None, tau_c: float = 35.0) -> dict:
    """What a fixed amount buys: repairs (classrooms, pupils made safer) vs new classrooms (new seats at the norm).
    Repairs go first where the most pupils sit in each bad classroom (national average used for the pupil count)."""
    led = repair_ledger(level, cost_classroom, cost_repair)
    n_rep = min(led["classrooms_bad"], float(np.floor(amount / led["cost_repair"] + 1e-9)))
    per_room = led["learners_in_bad"] / led["classrooms_bad"] if led["classrooms_bad"] else 0.0
    n_new = float(np.floor(amount / led["cost_classroom"] + 1e-9))
    return {"amount": amount, "repaired": n_rep, "pupils_made_safer": n_rep * per_room, "pupils_per_bad_room": per_room,
            "new_classrooms": n_new, "new_seats": n_new * tau_c, "ratio": led["cost_classroom"] / led["cost_repair"]}
