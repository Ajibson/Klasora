"""Klasora allocation MILP (PLAN.md §d), solved with scipy's HiGHS interface.

Variables (all >= 0): t_i new teachers, c_i new classrooms, u_i teachers for overcrowding,
y_i places for out-of-school children, r_p redeployments for within-state pairs p=(j->i),
k_i classrooms in bad condition repaired. t, c, r, k are integer; u, y are continuous.

Repairs have their own reserved budget (repair_budget). They do NOT add seats: classrooms in bad condition are
already in use, so a repair makes the pupils in it safer. Within the repair budget the solver repairs where the most
pupils sit per bad classroom, weighted by each unit's priority weight.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.optimize import Bounds, LinearConstraint, milp

COST_TIEBREAK = 1e-6  # tiny penalty per NGN million so the solver never spends money for nothing
REPAIR_SCALE = 1e-4   # repairs are ranked inside their own budget; kept small so the objective's units stay readable


@dataclass
class LPResult:
    new_teachers: np.ndarray
    new_classrooms: np.ndarray
    repaired_classrooms: np.ndarray
    net_redeployed: np.ndarray
    flows: pd.DataFrame  # columns: from_unit, to_unit, teachers
    status: str
    mip_gap: float | None
    objective: float


def redeploy_pairs(gaps: pd.DataFrame) -> list[tuple[int, int]]:
    """Within-state pairs (j -> i): j has teacher surplus, i has overcrowding or out-of-school children."""
    pairs = []
    by_state = gaps.reset_index(drop=True).groupby("state_code").indices
    for idx in by_state.values():
        donors = [j for j in idx if gaps.iloc[j]["teacher_surplus"] >= 1]
        receivers = [i for i in idx if gaps.iloc[i]["overcrowding_teacher_gap"] > 0 or gaps.iloc[i]["oos"] > 0]
        pairs += [(j, i) for j in donors for i in receivers if i != j]
    return pairs


def solve_allocation(gaps: pd.DataFrame, *, budget: float, max_classrooms: float | None,
                     max_new_teachers: float | None, redeploy: bool, tau_t: float, tau_c: float,
                     mu: float, horizon: float, cost_c: float, cost_t_year: float, cost_r: float,
                     max_redeploy_share: float, commit_classrooms: bool = False,
                     repair_budget: float = 0.0, repairable: np.ndarray | None = None,
                     repair_value: np.ndarray | None = None, cost_repair: float = 0.0,
                     time_limit: float = 30.0) -> LPResult:
    """commit_classrooms=True forces exactly max_classrooms to be built (a fixed policy commitment such
    as Hope-Edu's 13,000); the optimiser then only decides WHERE they go."""
    if commit_classrooms and max_classrooms is None:
        raise ValueError("commit_classrooms requires max_classrooms")
    main_budget = budget - repair_budget
    if repair_budget < 0 or main_budget < -1e-6:
        raise ValueError("The repair budget must be between zero and the total budget.")
    if commit_classrooms and max_classrooms * cost_c > main_budget * (1 + 1e-9) + 1e-6:
        raise ValueError(f"Budget too small to build the committed {max_classrooms:,} classrooms "
                         f"(needs {max_classrooms * cost_c:,.0f} NGN million).")
    g = gaps.reset_index(drop=True)
    n = len(g)
    pairs = redeploy_pairs(g) if redeploy else []
    p = len(pairs)
    T0, C0, U0, Y0, K0, R0 = 0, n, 2 * n, 3 * n, 4 * n, 5 * n
    nv = 5 * n + p
    use_repair = repair_budget > 0 and repairable is not None and cost_repair > 0
    K_ub = np.floor(np.asarray(repairable, dtype=float)) if use_repair else np.zeros(n)
    K_val = np.asarray(repair_value, dtype=float) if (use_repair and repair_value is not None) else np.ones(n)

    cost_t = horizon * cost_t_year
    obj = np.zeros(nv)
    obj[Y0:Y0 + n] = -g["weight"].to_numpy()
    obj[U0:U0 + n] = -mu * tau_t
    obj[T0:T0 + n] = COST_TIEBREAK * cost_t
    obj[C0:C0 + n] = COST_TIEBREAK * cost_c
    obj[K0:K0 + n] = -REPAIR_SCALE * K_val  # own budget, so this only ranks repairs; never competes with places
    obj[R0:] = COST_TIEBREAK * max(cost_r, 1e-3)

    lb = np.zeros(nv)
    ub = np.full(nv, np.inf)
    ub[Y0:Y0 + n] = g["oos"].to_numpy()
    ub[U0:U0 + n] = g["overcrowding_teacher_gap"].to_numpy()
    ub[K0:K0 + n] = K_ub
    if max_new_teachers is not None:
        ub[T0:T0 + n] = max_new_teachers
    if max_classrooms is not None:
        ub[C0:C0 + n] = max_classrooms

    rows, cols, vals, lo, hi = [], [], [], [], []
    r = 0

    def add(entries, lower, upper):
        nonlocal r
        for col, v in entries:
            rows.append(r); cols.append(col); vals.append(v)
        lo.append(lower); hi.append(upper)
        r += 1

    S_T = g["teacher_surplus"].to_numpy()
    S_C = g["classroom_surplus"].to_numpy()
    inflow = {i: [] for i in range(n)}
    outflow = {i: [] for i in range(n)}
    for k, (j, i) in enumerate(pairs):
        outflow[j].append(R0 + k)
        inflow[i].append(R0 + k)

    for i in range(n):
        # (2) seats: y_i - tau_c c_i <= tau_c S^C_i
        add([(Y0 + i, 1.0), (C0 + i, -tau_c)], -np.inf, tau_c * S_C[i])
        # (3) teacher balance: u_i + y_i/tau_t - t_i - in_i + out_i <= S^T_i
        ent = [(U0 + i, 1.0), (Y0 + i, 1.0 / tau_t), (T0 + i, -1.0)]
        ent += [(col, -1.0) for col in inflow[i]] + [(col, 1.0) for col in outflow[i]]
        add(ent, -np.inf, S_T[i])
        # (5) redeployment source cap
        if outflow[i]:
            add([(col, 1.0) for col in outflow[i]], -np.inf, np.floor(max_redeploy_share * S_T[i]))
    # (6) budget: teachers, classrooms and redeployment share what is left after the reserved repair budget
    add([(C0 + i, cost_c) for i in range(n)] + [(T0 + i, cost_t) for i in range(n)]
        + [(R0 + k, cost_r) for k in range(p)], -np.inf, main_budget)
    if use_repair:
        add([(K0 + i, cost_repair) for i in range(n)], -np.inf, repair_budget)
    # (7) policy caps
    if max_classrooms is not None:
        add([(C0 + i, 1.0) for i in range(n)], max_classrooms if commit_classrooms else -np.inf,
            max_classrooms)
    if max_new_teachers is not None:
        add([(T0 + i, 1.0) for i in range(n)], -np.inf, max_new_teachers)

    A = sparse.csr_array((vals, (rows, cols)), shape=(r, nv))
    integrality = np.zeros(nv)
    integrality[T0:T0 + n] = 1
    integrality[C0:C0 + n] = 1
    integrality[K0:K0 + n] = 1
    integrality[R0:] = 1

    res = milp(obj, integrality=integrality, bounds=Bounds(lb, ub),
               constraints=LinearConstraint(A, lo, hi),
               options={"time_limit": time_limit, "mip_rel_gap": 1e-3, "disp": False})
    if res.x is None:
        raise RuntimeError(f"Optimiser failed: {res.message}")

    x = np.round(res.x)
    flows_k = x[R0:]
    net = np.zeros(n)
    flow_rows = []
    for k, (j, i) in enumerate(pairs):
        if flows_k[k] > 0:
            net[i] += flows_k[k]
            net[j] -= flows_k[k]
            flow_rows.append((g.loc[j, "unit_id"], g.loc[i, "unit_id"], int(flows_k[k])))

    return LPResult(
        new_teachers=x[T0:T0 + n], new_classrooms=x[C0:C0 + n], repaired_classrooms=x[K0:K0 + n],
        net_redeployed=net,
        flows=pd.DataFrame(flow_rows, columns=["from_unit", "to_unit", "teachers"]),
        status="optimal" if res.status == 0 else str(res.message),
        mip_gap=getattr(res, "mip_gap", None), objective=float(-res.fun),
    )
