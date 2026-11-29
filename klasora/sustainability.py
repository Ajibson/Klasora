"""Sustainability targeting (CORE; track objective 3): where targeted sustainability curricula and reusable learning
materials drive the highest SDG 12 impact, and how much resource waste reuse avoids.

Targeting score (0-100, klasora.model.scores.sustainability_score):
  dropout risk      completion drop primary→JSS, JSS out-of-school rate, gender gap        (MICS 2021, UBEC 2022)
  resource pressure learners per teacher, per classroom, learners without a Basic Science book (UBEC 2022)
  learner volume    public primary + JSS enrolment, scaled to the largest state             (UBEC 2022)
  flood exposure    OPTIONAL, off by default: share of LGAs at high flood risk               (NIHSA 2026)

Rollout model (all ASSUMPTIONS, on sliders, documented in README):
  learners reached    = budget ÷ (textbooks per learner × cost per textbook), first cycle
  targeted rollout    the top-N states by score (default 10) share the learners in proportion to
                      score × basic-education enrolment, each capped at a coverage ceiling of its enrolment
                      (a transparent policy rule; leftover from capped states is re-shared)
  spread evenly       the same budget split equally across the 37 jurisdictions
  books not printed   = learners × textbooks per learner × (reuse cycles − 1)
  cost avoided        = books not printed × cost per textbook
  paper avoided (t)   = books not printed × kg per textbook ÷ 1,000

Sustainability curriculum (SDG 12.8; ASSUMPTIONS from klasora.config: kit_cost, kit_training_cost, kit_learners,
kit_reuse_years). A class kit = reusable climate/resource-use readers for one class + a teacher guide, and one
teacher trained to teach it. Same targeting score and allocation rule as the textbook rollout:
  classes equipped    = curriculum budget ÷ (kit cost + training cost per teacher)
  learners per year   = classes × learners per kit;   learner-years = learners per year × years a kit stays in use
  teachers trained    = classes (one teacher per class)
  readers not reprinted = learners per year × (years in use − 1)
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from klasora.data import load_units
from klasora.model.scores import SUSTAIN, add_derived, sustainability_score

DEFAULTS = {"books_per_learner": 3, "reuse_cycles": 3, "cost_per_book_ngn": 1_500, "kg_per_book": 0.25,
            "budget_ngn": 1.5e9, "coverage": 0.5}
RANGES = {"books_per_learner": (1, 6), "reuse_cycles": (1, 6), "cost_per_book_ngn": (800, 3_000),
          "kg_per_book": (0.15, 0.4), "budget_ngn": (0.5e9, 10e9), "coverage": (0.1, 1.0)}


@dataclass(frozen=True)
class Rollout:
    budget_ngn: float = DEFAULTS["budget_ngn"]
    books_per_learner: float = DEFAULTS["books_per_learner"]
    reuse_cycles: float = DEFAULTS["reuse_cycles"]
    cost_per_book_ngn: float = DEFAULTS["cost_per_book_ngn"]
    kg_per_book: float = DEFAULTS["kg_per_book"]
    coverage: float = DEFAULTS["coverage"]
    top_n: int = 10
    w_dropout: float = 1.0
    w_pressure: float = 1.0
    w_volume: float = 1.0
    w_flood: float = 0.0


def targeting_table(r: Rollout = Rollout()) -> pd.DataFrame:
    s = add_derived(load_units("state"))
    score, comps = sustainability_score(s, {"dropout": r.w_dropout, "pressure": r.w_pressure,
                                            "volume": r.w_volume, "flood": r.w_flood})
    t = s[["unit_id", "unit_name", "zone", "basic_enrol", "completion_drop_pp", "jss_oos_rate_pct", "pry_gpi",
           "jss_gpi", "gender_gap", "ltr", "lcr", "textbook_gap", "flood_high_risk_lga_share"]].copy()
    for k in comps:
        t[f"c_{k}"] = comps[k]
    t["score"] = score
    # points each component contributes to the score (for "Why this place?")
    w = {"dropout": r.w_dropout, "pressure": r.w_pressure, "volume": r.w_volume, "flood": r.w_flood}
    tot = sum(w.values())
    for k in comps:
        t[f"pts_{k}"] = comps[k] * w[k] / tot * 100
    return t.sort_values("score", ascending=False).reset_index(drop=True)


def _waste(learners: float, r: Rollout) -> dict:
    books_not_printed = learners * r.books_per_learner * max(r.reuse_cycles - 1, 0)
    return {"textbooks_not_printed": books_not_printed,
            "cost_avoided_ngn": books_not_printed * r.cost_per_book_ngn,
            "paper_avoided_tonnes": books_not_printed * r.kg_per_book / 1_000}


def _allocate(t: pd.DataFrame, total: int, top_n: int, cap: pd.Series) -> pd.Series:
    """Share `total` across the top-N rows in proportion to score × enrolment, each capped; re-share what capped
    rows cannot take."""
    out = pd.Series(0, index=t.index)
    left, active = int(total), list(t.index[: int(top_n)])
    while left > 0 and active:
        w = t.loc[active, "score"] * t.loc[active, "basic_enrol"]
        share = (w / w.sum() * left).astype(int)
        give = share.clip(upper=cap.loc[active] - out.loc[active])
        if give.sum() == 0:
            break
        out.loc[active] += give
        left -= int(give.sum())
        active = [i for i in active if out.loc[i] < cap.loc[i]]
    return out


def rollout(r: Rollout = Rollout()) -> tuple[pd.DataFrame, dict]:
    t = targeting_table(r)
    per_learner = r.books_per_learner * r.cost_per_book_ngn
    t["cap"] = (t["basic_enrol"] * r.coverage).astype(int)
    t["learners_targeted"] = _allocate(t, int(r.budget_ngn // per_learner), r.top_n, t["cap"])

    each = r.budget_ngn / len(t)
    t["learners_even"] = [int(min(c, each // per_learner)) for c in t["cap"]]

    def summary(col: str) -> dict:
        n = float(t[col].sum())
        spent = n * per_learner
        return {"learners_reached": n, "learners_served_all_cycles": n * r.reuse_cycles,
                "states_reached": int((t[col] > 0).sum()),
                "score_weighted_reach": float((t[col] * t["score"] / 100).sum()),
                "cost_ngn": spent,
                "cost_per_learner_per_cycle_ngn": spent / (n * r.reuse_cycles) if n else None,
                **_waste(n, r)}

    tgt, even = summary("learners_targeted"), summary("learners_even")
    gain = tgt["score_weighted_reach"] / even["score_weighted_reach"] - 1 if even["score_weighted_reach"] else None
    return t, {"targeted": tgt, "even": even, "targeting_gain": gain, "assumptions": r.__dict__,
               "components": {k: v[0] for k, v in SUSTAIN.items()}}


@dataclass(frozen=True)
class Curriculum:
    """Sustainability-curriculum rollout (SDG 12.8). Defaults come from the labelled assumptions in klasora.config."""
    budget_ngn: float = 0.5e9
    kit_cost_ngn: float | None = None          # None -> PARAMS kit_cost
    training_cost_ngn: float | None = None     # None -> PARAMS kit_training_cost
    learners_per_kit: float | None = None      # None -> PARAMS kit_learners
    years_in_use: float | None = None          # None -> PARAMS kit_reuse_years

    def resolved(self) -> dict:
        from klasora.config import PARAMS
        return {"budget_ngn": self.budget_ngn,
                "kit_cost_ngn": self.kit_cost_ngn if self.kit_cost_ngn is not None else PARAMS["kit_cost"].value * 1e6,
                "training_cost_ngn": (self.training_cost_ngn if self.training_cost_ngn is not None
                                      else PARAMS["kit_training_cost"].value * 1e6),
                "learners_per_kit": (self.learners_per_kit if self.learners_per_kit is not None
                                     else PARAMS["kit_learners"].value),
                "years_in_use": self.years_in_use if self.years_in_use is not None else PARAMS["kit_reuse_years"].value}


def curriculum_rollout(c: Curriculum = Curriculum(), r: Rollout = Rollout()) -> tuple[pd.DataFrame, dict]:
    """Classes equipped and teachers trained per state, in the same top-N states as the textbook rollout."""
    p = c.resolved()
    t = targeting_table(r)
    per_class = p["kit_cost_ngn"] + p["training_cost_ngn"]
    n = p["learners_per_kit"]
    cap = (t["basic_enrol"] * r.coverage / n).astype(int)                 # classes, at most the coverage ceiling
    t["classes_targeted"] = _allocate(t, int(p["budget_ngn"] // per_class), r.top_n, cap)
    each = p["budget_ngn"] / len(t)
    t["classes_even"] = [int(min(k, each // per_class)) for k in cap]

    def summary(col: str) -> dict:
        classes = float(t[col].sum())
        learners = classes * n
        spent = classes * per_class
        return {"classes_equipped": classes, "teachers_trained": classes, "learners_per_year": learners,
                "learner_years": learners * p["years_in_use"], "states_reached": int((t[col] > 0).sum()),
                "score_weighted_reach": float((t[col] * n * t["score"] / 100).sum()), "cost_ngn": spent,
                "cost_per_learner_year_ngn": spent / (learners * p["years_in_use"]) if learners else None,
                "readers_not_reprinted": learners * max(p["years_in_use"] - 1, 0)}

    tgt, even = summary("classes_targeted"), summary("classes_even")
    gain = tgt["score_weighted_reach"] / even["score_weighted_reach"] - 1 if even["score_weighted_reach"] else None
    return t[["unit_name", "score", "classes_targeted", "classes_even"]], {
        "targeted": tgt, "even": even, "targeting_gain": gain, "assumptions": p, "cost_per_class_ngn": per_class}
