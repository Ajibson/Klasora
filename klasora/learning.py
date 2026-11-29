"""Learning quality in Nigeria: foundational reading and numeracy (MICS 2021, children aged 7-14) by state, sex,
urban/rural and household wealth, set against the resources each state has (UBEC 2022).

Sources (data/SOURCES.md §9): UNICEF Education Fact Sheets 2023, table "Foundational reading/numeracy skills (7 to 14)
by state and socio-economic categories", printed p.23. Blank cells in the source (group not reported) stay missing.
National figures here are OUR population-weighted averages of the 37 state rates (weights: UBEC 2022 population aged
6-14), not a published MICS national figure.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from klasora.config import PARAMS
from klasora.data import load_units
from klasora.model.condition import with_condition
from klasora.model.gaps import compute_gaps

SKILLS = {"reading": "Foundational reading", "numeracy": "Foundational numeracy"}
GROUPS = {"total": "All children", "male": "Boys", "female": "Girls", "urban": "Urban", "rural": "Rural",
          "poorest": "Poorest fifth", "richest": "Richest fifth"}
ZONE_NAMES = {"NW": "North-West", "NE": "North-East", "NC": "North-Central", "SW": "South-West", "SE": "South-East",
              "SS": "South-South"}
SOURCE = "MICS 2021 (UNICEF Education Fact Sheets 2023, p.23)"


def learning_table() -> pd.DataFrame:
    """One row per state: learning rates (%), gaps, and the resource indicators they are compared with."""
    s = with_condition(compute_gaps(load_units("state"), PARAMS), "state")
    s["weight_pop"] = s["primary_age_pop"] + s["pop_12_14"]  # ages 6-14, closest UBEC match to MICS ages 7-14
    for k in SKILLS:
        s[f"{k}_girl_gap"] = s[f"{k}_female_pct"] - s[f"{k}_male_pct"]          # girls minus boys (points)
        s[f"{k}_urban_rural_gap"] = s[f"{k}_urban_pct"] - s[f"{k}_rural_pct"]
        s[f"{k}_wealth_gap"] = s[f"{k}_richest_pct"] - s[f"{k}_poorest_pct"]
        s[f"children_without_{k}"] = s["weight_pop"] * (1 - s[f"{k}_total_pct"] / 100)
    s["bad_share"] = s["classrooms_bad"] / s["classrooms"]
    s["zone_name"] = s["zone"].map(ZONE_NAMES)
    return s


def _wavg(d: pd.DataFrame, col: str) -> float:
    v = d[[col, "weight_pop"]].dropna()
    return float(np.average(v[col], weights=v["weight_pop"])) if len(v) else float("nan")


def national(skill: str = "reading") -> dict:
    """Population-weighted national rates by group (our calculation) plus headline counts."""
    s = learning_table()
    out = {g: _wavg(s, f"{skill}_{g}_pct") for g in GROUPS}
    out["groups_reported"] = {g: int(s[f"{skill}_{g}_pct"].notna().sum()) for g in GROUPS}
    # Paired comparisons only over states that report BOTH groups (blank cells differ by group)
    out["pairs"] = {}
    for g1, g2 in (("female", "male"), ("urban", "rural"), ("richest", "poorest")):
        both = s.dropna(subset=[f"{skill}_{g1}_pct", f"{skill}_{g2}_pct"])
        out["pairs"][f"{g1}_vs_{g2}"] = {g1: _wavg(both, f"{skill}_{g1}_pct"), g2: _wavg(both, f"{skill}_{g2}_pct"),
                                         "states": int(len(both))}
    out["children_without"] = float(s[f"children_without_{skill}"].sum())
    out["children_total"] = float(s["weight_pop"].sum())
    out["states_below_10"] = s.loc[s[f"{skill}_total_pct"] < 10, "unit_name"].tolist()
    lo, hi = s.nsmallest(1, f"{skill}_total_pct").iloc[0], s.nlargest(1, f"{skill}_total_pct").iloc[0]
    out["lowest"] = (lo["unit_name"], float(lo[f"{skill}_total_pct"]))
    out["highest"] = (hi["unit_name"], float(hi[f"{skill}_total_pct"]))
    out["by_zone"] = s.groupby("zone_name").apply(lambda d: _wavg(d, f"{skill}_total_pct"), include_groups=False) \
        .sort_values().to_dict()
    nw_ne = s[s["zone"].isin(["NW", "NE"])]
    out["north_share_of_children_without"] = float(nw_ne[f"children_without_{skill}"].sum()
                                                   / s[f"children_without_{skill}"].sum())
    return out


ASSOCIATIONS = {"oos_rate": "Out-of-school rate", "lcr": "Learners per classroom", "ltr": "Learners per teacher",
                "bad_share": "Share of classrooms in bad condition", "pry_gpi": "Girls per boy enrolled"}


def associations(skill: str = "reading") -> pd.DataFrame:
    """Spearman rank correlation across the 37 states between the skill rate and resource/access indicators.
    Association only: states differ in many ways (poverty, insecurity, language), so this is not a causal effect."""
    s = learning_table()
    rows = [{"indicator": k, "label": v, "rho": float(s[f"{skill}_total_pct"].corr(s[k], method="spearman"))}
            for k, v in ASSOCIATIONS.items()]
    return pd.DataFrame(rows).sort_values("rho")


def learning_priority_effect(budget: float = 500_000, max_classrooms: int = 13_000,
                             max_teachers: int = 194_876, weight: float = 1.0, bottom_n: int = 10) -> dict:
    """How much of the new-teacher allocation reaches the bottom-N reading states under the 'Balanced' priority vs
    'Learning poverty first' (same budget and caps). Uses the same optimiser as the Scenario Planner."""
    from klasora.optimiser.scenarios import ScenarioInput, run_scenario
    s = learning_table()
    low = set(s.nsmallest(bottom_n, "reading_total_pct")["unit_name"])
    out = {"bottom_states": sorted(low), "bottom_n": bottom_n}
    for key, ov in {"balanced": {}, "learning": {"learning_weight": weight}}.items():
        r = run_scenario(ScenarioInput("state", budget, max_classrooms, max_teachers, commit_classrooms=True,
                                       overrides=ov))
        a = r.allocation
        in_low = a["unit_name"].isin(low)
        out[key] = {"scenario_id": r.scenario_id,
                    "teachers_share": float(a.loc[in_low, "new_teachers"].sum() / max(a["new_teachers"].sum(), 1)),
                    "classrooms_share": float(a.loc[in_low, "new_classrooms"].sum()
                                              / max(a["new_classrooms"].sum(), 1)),
                    "places_in_low": float(a.loc[in_low, "places"].sum()),
                    "places_total": r.metrics["places_created"]}
    return out
