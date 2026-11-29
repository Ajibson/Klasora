"""Global Lens: benchmark a focus country against peer groups using the PROVIDED datasets.

Data are produced by scripts/build_global_lens.py (no imputation; every value has a year and quality tag).
Peer membership uses the World Bank country classification (external, cited). Benchmarks are the peer median and
inter-quartile range over countries that HAVE the indicator; the focus country's own year and quality are shown.
"""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from klasora.config import PROCESSED_DIR

INDICATORS = {
    "lays": ("Learning-adjusted years of schooling", "years", "lays_year", "lays_quality", True),
    "no_formal_2020": ("Population with no formal education, 2020", "%", None, "no_formal_quality", False),
    "pri_ner": ("Primary net enrolment (avg of girls and boys)", "%", "pri_year", "pri_quality", True),
    "pri_gpi": ("Gender parity, primary net enrolment (girls ÷ boys)", "ratio", "pri_year", "pri_quality", True),
    "pri_gap_pts": ("Primary enrolment gender gap (girls − boys)", "pts", "pri_year", "pri_quality", True),
    "sec_ner": ("Secondary net enrolment (avg of girls and boys)", "%", "sec_year", "sec_quality", True),
    "sec_gpi": ("Gender parity, secondary net enrolment", "ratio", "sec_year", "sec_quality", True),
    "oos_female_share": ("Girls' share of out-of-school children", "share", "oos_year", "oos_quality", False),
}
PEER_GROUPS = {
    "Sub-Saharan Africa": ("region", "Sub-Saharan Africa"),
    "Low income": ("income", "Low income"),
    "Lower-middle income": ("income", "Lower middle income"),
    "World (all countries)": (None, None),
}


@lru_cache(maxsize=8)
def _read(path: str, mtime_ns: int) -> pd.DataFrame:
    return pd.read_csv(path)


def _csv(name: str) -> pd.DataFrame:
    p = PROCESSED_DIR / name
    return _read(str(p), p.stat().st_mtime_ns)  # re-read whenever the file changes (hot-reload safe)


def latest() -> pd.DataFrame:
    return _csv("global_lens_latest.csv")


def series() -> pd.DataFrame:
    return _csv("global_lens_series.csv")


def clusters() -> pd.DataFrame:
    return _csv("global_lens_clusters.csv")


def find_country(name_or_code: str) -> pd.Series:
    d = latest()
    k = name_or_code.strip().lower()
    hit = d[(d["code"].str.lower() == k) | (d["entity"].str.lower() == k) | (d["name"].str.lower() == k)]
    if hit.empty:
        hit = d[d["entity"].str.lower().str.contains(k, regex=False)]
    if len(hit) != 1:
        raise KeyError(f"No unique country matches '{name_or_code}'.")
    return hit.iloc[0]


def peers(group: str, custom: list[str] | None = None) -> pd.DataFrame:
    d = latest()
    if group == "Custom":
        return d[d["code"].isin(custom or [])]
    field, value = PEER_GROUPS[group]
    return d if field is None else d[d[field] == value]


def benchmark(country: str, group: str, indicator: str, custom: list[str] | None = None) -> dict:
    label, unit, year_col, q_col, higher_better = INDICATORS[indicator]
    c = find_country(country)
    p = peers(group, custom)
    p = p[p["code"] != c["code"]]
    vals = p[indicator].dropna()
    v = c[indicator]
    out = {
        "country": c["entity"], "indicator": label, "unit": unit, "peer_group": group,
        "value": None if pd.isna(v) else float(v),
        "year": None if (year_col is None or pd.isna(c.get(year_col))) else int(c[year_col]),
        "quality": c[q_col], "peers_with_data": int(len(vals)),
        "peer_median": float(vals.median()) if len(vals) else None,
        "peer_p25": float(vals.quantile(0.25)) if len(vals) else None,
        "peer_p75": float(vals.quantile(0.75)) if len(vals) else None,
    }
    if out["value"] is not None and len(vals):
        better = (vals < v) if higher_better else (vals > v)
        out["share_of_peers_doing_worse"] = float(better.mean())
        out["gap_to_median"] = out["value"] - out["peer_median"]
    if indicator == "no_formal_2020" and not pd.isna(c.get("no_formal_2015")):
        out["value_2015"] = float(c["no_formal_2015"])
    return out


AGGREGATES = {"Sub-Saharan Africa": "Sub-Saharan Africa (WB)", "Low income": "Low-income countries",
              "Lower-middle income": "Lower-middle-income countries"}


def gpi_series(entity: str, level: str = "Primary") -> pd.DataFrame:
    """Girls ÷ boys net enrolment by year for a country or a provided aggregate (years with both sexes only)."""
    s = series()
    s = s[(s["entity"] == entity) & s["indicator"].str.startswith(f"{level} net enrolment")]
    w = s.assign(sex=s["indicator"].str.rsplit(", ", n=1).str[-1]).pivot_table(index="year", columns="sex",
                                                                               values="value")
    if not {"female", "male"} <= set(w.columns):
        return pd.DataFrame(columns=["year", "gpi"])
    w = w.dropna(subset=["female", "male"])
    return pd.DataFrame({"year": w.index.astype(int), "gpi": (w["female"] / w["male"]).values})


def enrolment_gap_children(primary_age_pop: float, country: str = "Nigeria",
                           group: str = "Sub-Saharan Africa") -> dict:
    """Children who would need to be enrolled for the country's primary net enrolment to reach the peer median.

    Illustrative: applies the country's latest provided net-enrolment gap (points) to a current primary-age
    population, so the two can be from different years. The result says which year the rate is from.
    """
    b = benchmark(country, group, "pri_ner")
    pts = max(0.0, -(b.get("gap_to_median") or 0.0))
    return {**b, "gap_pts": pts, "children": pts / 100 * primary_age_pop}


def cluster_profiles() -> pd.DataFrame:
    c = clusters()
    prof = c.groupby("cluster").agg(countries=("code", "size"), lays=("lays", "median"),
                                    no_formal_2020=("no_formal_2020", "median"), pri_ner=("pri_ner", "median"),
                                    pri_gpi=("pri_gpi", "median")).reset_index()
    examples = c.groupby("cluster")["entity"].apply(lambda s: ", ".join(sorted(s)[:6]))
    prof["examples"] = prof["cluster"].map(examples)
    return prof
