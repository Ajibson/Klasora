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


# ---- Global trends (provided aggregates only) --------------------------------------------------------------------
# The seven World Bank regions in the provided out-of-school file sum exactly to its "World" row (checked in tests).
WB_REGIONS = ["Sub-Saharan Africa", "South Asia", "East Asia and Pacific", "Middle East and North Africa",
              "Latin America and Caribbean", "Europe and Central Asia", "North America"]
_OOS_NAME = {r: f"{r} (WB)" for r in WB_REGIONS} | {"East Asia and Pacific": "East Asia and the Pacific (WB)"}
_ENR_NAME = {r: f"{r} (WB)" for r in WB_REGIONS}
INCOME_AGGS = {"Low income": "Low-income countries", "Lower-middle income": "Lower-middle-income countries",
               "Upper-middle income": "Upper-middle-income countries", "High income": "High-income countries"}


def oos_by_region() -> pd.DataFrame:
    """Out-of-school children, adolescents and youth (primary + secondary age, both sexes) by World Bank region and
    year, from the provided file's aggregate rows. Columns: year, region, value, plus World totals and girls' share."""
    s = series()
    s = s[s["indicator"].str.startswith("Out-of-school")]
    tot = s.groupby(["entity", "year"])["value"].sum()
    girls = s[s["indicator"].str.endswith("female")].set_index(["entity", "year"])["value"]
    rows = [{"year": int(y), "region": r, "value": float(v)}
            for r, name in _OOS_NAME.items() if name in tot.index.get_level_values(0)
            for y, v in tot.loc[name].items()]
    out = pd.DataFrame(rows)
    world = tot.loc["World"]
    out["world"] = out["year"].map(world)
    out["world_girls_share"] = out["year"].map(girls.loc["World"] / world)
    return out.sort_values(["region", "year"]).reset_index(drop=True)


def gpi_change(level: str = "Primary") -> pd.DataFrame:
    """Girls ÷ boys net enrolment for each region and income group: first year ≥ 1990 with both sexes vs latest."""
    rows = []
    groups = [("Region", r, _ENR_NAME[r]) for r in WB_REGIONS] + \
             [("Income", k, v) for k, v in INCOME_AGGS.items()] + [("World", "World", "World")]
    for kind, label, name in groups:
        g = gpi_series(name, level)
        if g.empty:
            continue
        rows.append({"kind": kind, "group": label, "first_year": int(g["year"].iloc[0]), "first": g["gpi"].iloc[0],
                     "last_year": int(g["year"].iloc[-1]), "last": g["gpi"].iloc[-1],
                     "quality": "sparse" if g["year"].iloc[-1] < 2015 else "reported"})
    return pd.DataFrame(rows)


def lays_by_income() -> pd.DataFrame:
    """Country learning-adjusted years (latest provided year) with World Bank income group, for distributions."""
    d = latest().dropna(subset=["lays", "income"])
    return d[["entity", "code", "income", "lays", "lays_year", "lays_quality"]].copy()


def enrolment_by_region(level: str = "Secondary") -> pd.DataFrame:
    """Net enrolment (average of girls and boys, years with both) by World Bank region and World, from the provided
    aggregates. Columns: group, year, value."""
    s = series()
    s = s[s["indicator"].str.startswith(f"{level} net enrolment")]
    rows = []
    for label, name in list(_ENR_NAME.items()) + [("World", "World")]:
        d = s[s["entity"] == name].pivot_table(index="year", columns="indicator", values="value").dropna()
        if d.shape[1] == 2:
            rows += [{"group": label, "year": int(y), "value": float(v)} for y, v in d.mean(axis=1).items()]
    return pd.DataFrame(rows)


def no_formal_world() -> pd.DataFrame:
    """Share of the population with no formal education, World aggregate, all provided years (1990-2020)."""
    s = series()
    return s[(s["entity"] == "World") & (s["indicator"] == "No formal education (%)")][["year", "value"]] \
        .sort_values("year").reset_index(drop=True)


def global_trends_summary() -> dict:
    """Headline facts for the global-trends section, all computed from the provided files."""
    o = oos_by_region()
    first, last = int(o["year"].min()), int(o["year"].max())
    w0, w1 = o.loc[o["year"] == first, "world"].iloc[0], o.loc[o["year"] == last, "world"].iloc[0]
    ssa = o[o["region"] == "Sub-Saharan Africa"].set_index("year")["value"]
    sa = o[o["region"] == "South Asia"].set_index("year")["value"]
    cross = next((int(y) for y in ssa.index if ssa[y] > sa[y]), None)
    w2015 = o.loc[o["year"] == 2015, "world"].iloc[0] if (o["year"] == 2015).any() else None
    g = gpi_change("Primary").set_index("group")
    lays = series()
    lays = lays[(lays["indicator"] == "LAYS") & lays["entity"].isin(INCOME_AGGS.values())]
    ly = int(lays["year"].max())
    lv = lays[lays["year"] == ly].set_index("entity")["value"]
    nf = no_formal_world().set_index("year")["value"]
    se = enrolment_by_region("Secondary")
    se_last = se.loc[se.groupby("group")["year"].idxmax()].set_index("group")
    return {
        "sec_ner_ssa": float(se_last.loc["Sub-Saharan Africa", "value"]),
        "sec_ner_ssa_year": int(se_last.loc["Sub-Saharan Africa", "year"]),
        "sec_ner_world": float(se_last.loc["World", "value"]), "sec_ner_world_year": int(se_last.loc["World", "year"]),
        "oos_first_year": first, "oos_last_year": last, "oos_world_first": float(w0), "oos_world_last": float(w1),
        "oos_world_change": float(w1 / w0 - 1),
        "oos_world_2015": None if w2015 is None else float(w2015),
        "oos_change_since_2015": None if w2015 is None else float(w1 / w2015 - 1),
        "ssa_share_first": float(ssa[first] / w0), "ssa_share_last": float(ssa[last] / w1),
        "ssa_first": float(ssa[first]), "ssa_last": float(ssa[last]), "ssa_overtakes_south_asia": cross,
        "girls_share_first": float(o.loc[o["year"] == first, "world_girls_share"].iloc[0]),
        "girls_share_last": float(o.loc[o["year"] == last, "world_girls_share"].iloc[0]),
        "gpi_world_first": float(g.loc["World", "first"]), "gpi_world_last": float(g.loc["World", "last"]),
        "gpi_world_last_year": int(g.loc["World", "last_year"]),
        "gpi_low_first": float(g.loc["Low income", "first"]), "gpi_low_last": float(g.loc["Low income", "last"]),
        "gpi_low_last_year": int(g.loc["Low income", "last_year"]),
        "lays_year": ly, "lays_high": float(lv[INCOME_AGGS["High income"]]),
        "lays_low": float(lv[INCOME_AGGS["Low income"]]),
        "lays_lmic": float(lv[INCOME_AGGS["Lower-middle income"]]),
        "no_formal_first_year": int(nf.index.min()), "no_formal_first": float(nf.iloc[0]),
        "no_formal_last_year": int(nf.index.max()), "no_formal_last": float(nf.iloc[-1]),
    }


def cluster_profiles() -> pd.DataFrame:
    c = clusters()
    prof = c.groupby("cluster").agg(countries=("code", "size"), lays=("lays", "median"),
                                    no_formal_2020=("no_formal_2020", "median"), pri_ner=("pri_ner", "median"),
                                    pri_gpi=("pri_gpi", "median")).reset_index()
    examples = c.groupby("cluster")["entity"].apply(lambda s: ", ".join(sorted(s)[:6]))
    prof["examples"] = prof["cluster"].map(examples)
    return prof
