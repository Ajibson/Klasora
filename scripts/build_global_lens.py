"""Global Lens: ingest the four PROVIDED datasets, tag data quality, benchmark and cluster countries.

Inputs (provided by the organisers, kept unchanged in data/raw/provided/):
  gender_edu_gap.csv           net enrolment (primary, secondary) by sex; tertiary gross enrolment. Years >= 1990 only
                               (pre-1990 rows look modelled and are EXCLUDED; the count is reported).
  out_of_school_children.csv   out-of-school children, adolescents and youth (primary + secondary age), male/female.
  learning_adjusted_years.csv  learning-adjusted years of schooling (LAYS), 2010/2017/2018/2020.
  basic_edu_share.csv          share of population with no formal education (2015, 2020 for countries).
External (cited in data/SOURCES.md): World Bank country classification (region, income) for peer membership only.

Rules followed: no imputation; every value carries its year and a quality tag
(reported / sparse = older than 2015 / carried_forward = identical to the previous year / missing);
no modelling beyond benchmarking and k-means clustering on countries with complete features.

Outputs: data/processed/global_lens_latest.csv, global_lens_series.csv, global_lens_clusters.csv,
         global_lens_checks.json
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "data" / "raw" / "provided"
OUT = ROOT / "data" / "processed"
CLASS = ROOT / "data" / "raw" / "manual" / "wb_country_classification.csv"
SPARSE_BEFORE = 2015
CLUSTER_FEATURES = ["lays", "no_formal_2020", "pri_ner", "pri_gpi"]


def is_country(code) -> bool:
    return isinstance(code, str) and len(code) == 3 and not code.startswith("OWID")


def load():
    g = pd.read_csv(P / "gender_edu_gap.csv")
    g.columns = ["entity", "code", "year", "ter_f", "ter_m", "sec_m", "sec_f", "pri_f", "pri_m"]
    o = pd.read_csv(P / "out_of_school_children.csv")
    o.columns = ["entity", "code", "year", "oos_m", "oos_f"]
    lays = pd.read_csv(P / "learning_adjusted_years.csv")
    lays.columns = ["entity", "code", "year", "lays"]
    b = pd.read_csv(P / "basic_edu_share.csv")
    b.columns = ["entity", "code", "year", "no_formal", "some_formal"]
    return g, o, lays, b


def latest_pair(df, f, m, prefix):
    d = df[df["year"] >= 1990].dropna(subset=[f, m])
    d = d.sort_values("year").groupby("code").tail(1)
    out = pd.DataFrame({"code": d["code"], f"{prefix}_ner_f": d[f], f"{prefix}_ner_m": d[m], f"{prefix}_year": d["year"]})
    out[f"{prefix}_ner"] = (out[f"{prefix}_ner_f"] + out[f"{prefix}_ner_m"]) / 2
    out[f"{prefix}_gap_pts"] = out[f"{prefix}_ner_f"] - out[f"{prefix}_ner_m"]
    out[f"{prefix}_gpi"] = out[f"{prefix}_ner_f"] / out[f"{prefix}_ner_m"]
    out[f"{prefix}_quality"] = np.where(out[f"{prefix}_year"] < SPARSE_BEFORE, "sparse", "reported")
    return out


def build():
    g, o, lays, b = load()
    checks = {"gender_rows_total": int(len(g)), "gender_rows_pre1990_excluded": int((g["year"] < 1990).sum())}
    g = g[g["year"] >= 1990]

    # --- latest value per country, with year + quality -------------------------------------------------
    pri = latest_pair(g[g["code"].map(is_country)], "pri_f", "pri_m", "pri")
    sec = latest_pair(g[g["code"].map(is_country)], "sec_f", "sec_m", "sec")

    lc = lays[lays["code"].map(is_country)].sort_values("year")
    lc["prev"] = lc.groupby("code")["lays"].shift()
    last = lc.groupby("code").tail(1).copy()
    last["lays_quality"] = np.where(np.isclose(last["lays"], last["prev"], atol=1e-6), "carried_forward", "reported")
    lay = last[["code", "lays", "year", "lays_quality"]].rename(columns={"year": "lays_year"})
    lay = lay.merge(lc[lc["year"] == 2017][["code", "lays"]].rename(columns={"lays": "lays_2017"}), on="code", how="left")

    bc = b[b["code"].map(is_country) & b["year"].isin([2015, 2020])]
    nf = bc.pivot_table(index="code", columns="year", values="no_formal").rename(
        columns={2015: "no_formal_2015", 2020: "no_formal_2020"}).reset_index()
    nf["no_formal_change_pts"] = nf["no_formal_2020"] - nf["no_formal_2015"]

    oc = o[o["code"].map(is_country)].dropna(subset=["oos_m", "oos_f"]).sort_values("year").groupby("code").tail(1)
    oos = pd.DataFrame({"code": oc["code"], "oos_total": oc["oos_m"] + oc["oos_f"], "oos_year": oc["year"],
                        "oos_female_share": oc["oos_f"] / (oc["oos_m"] + oc["oos_f"])})
    oos["oos_quality"] = np.where(oos["oos_year"] < SPARSE_BEFORE, "sparse", "reported")

    cls = pd.read_csv(CLASS).rename(columns={"iso3": "code"})
    for col in ("region", "income", "name"):
        cls[col] = cls[col].astype(str).str.strip()  # the WB API pads some labels with spaces
    names = pd.concat([d[["entity", "code"]] for d in (g, o, lays, b)]).dropna().drop_duplicates("code")
    latest = cls.merge(names, on="code", how="left")
    for t in (pri, sec, lay, nf, oos):
        latest = latest.merge(t, on="code", how="left")
    latest["entity"] = latest["entity"].fillna(latest["name"])
    for prefix in ("pri", "sec", "oos"):
        latest[f"{prefix}_quality"] = latest[f"{prefix}_quality"].fillna("missing")
    latest["lays_quality"] = latest["lays_quality"].fillna("missing")
    latest["no_formal_quality"] = np.where(latest["no_formal_2020"].isna(), "missing", "reported")
    has_any = latest[["pri_ner", "sec_ner", "lays", "no_formal_2020", "oos_total"]].notna().any(axis=1)
    latest = latest[has_any].reset_index(drop=True)

    # --- clustering: k-means on countries with ALL features (no imputation) ---------------------------
    feat = latest.dropna(subset=CLUSTER_FEATURES).copy()
    X = StandardScaler().fit_transform(feat[CLUSTER_FEATURES])
    sil = {}
    for k in range(3, 7):
        km = KMeans(n_clusters=k, n_init=25, random_state=42).fit(X)
        sil[k] = float(silhouette_score(X, km.labels_))
    k_best = max(sil, key=sil.get)
    km = KMeans(n_clusters=k_best, n_init=25, random_state=42).fit(X)
    feat["cluster_raw"] = km.labels_
    order = feat.groupby("cluster_raw")["lays"].mean().sort_values().index  # 1 = lowest learning
    remap = {c: i + 1 for i, c in enumerate(order)}
    feat["cluster"] = feat["cluster_raw"].map(remap)
    # nearest peers in standardised feature space
    Xdf = pd.DataFrame(X, index=feat["code"])
    nearest = {}
    for code in feat["code"]:
        d = np.sqrt(((Xdf - Xdf.loc[code]) ** 2).sum(axis=1)).drop(code).nsmallest(5)
        nearest[code] = ",".join(d.index)
    feat["nearest_peers"] = feat["code"].map(nearest)
    clusters = feat[["code", "entity", "region", "income", "cluster", "nearest_peers", *CLUSTER_FEATURES]]
    latest = latest.merge(clusters[["code", "cluster", "nearest_peers"]], on="code", how="left")

    # --- tidy series for trend views (countries + provided aggregates), 1990+ ---------------------------
    s = []
    for col, ind in [("pri_f", "Primary net enrolment, female"), ("pri_m", "Primary net enrolment, male"),
                     ("sec_f", "Secondary net enrolment, female"), ("sec_m", "Secondary net enrolment, male")]:
        d = g.dropna(subset=[col])
        s.append(pd.DataFrame({"entity": d["entity"], "code": d["code"], "indicator": ind, "year": d["year"],
                               "value": d[col]}))
    for col, ind in [("oos_m", "Out-of-school, male"), ("oos_f", "Out-of-school, female")]:
        d = o[o["year"] >= 1990].dropna(subset=[col])
        s.append(pd.DataFrame({"entity": d["entity"], "code": d["code"], "indicator": ind, "year": d["year"],
                               "value": d[col]}))
    s.append(pd.DataFrame({"entity": lays["entity"], "code": lays["code"], "indicator": "LAYS",
                           "year": lays["year"], "value": lays["lays"]}))
    d = b[b["year"] >= 1990]
    s.append(pd.DataFrame({"entity": d["entity"], "code": d["code"], "indicator": "No formal education (%)",
                           "year": d["year"], "value": d["no_formal"]}))
    series = pd.concat(s, ignore_index=True)
    series["is_aggregate"] = ~series["code"].map(is_country)

    n = latest.set_index("code").loc["NGA"]
    checks.update({
        "countries_in_latest": int(len(latest)),
        "coverage": {c: int(latest[c].notna().sum()) for c in ["pri_ner", "sec_ner", "lays", "no_formal_2020", "oos_total"]},
        "lays_carried_forward_countries": int((latest["lays_quality"] == "carried_forward").sum()),
        "cluster_features": CLUSTER_FEATURES, "clustered_countries": int(len(feat)),
        "excluded_from_clustering_incomplete": int(len(latest) - len(feat)),
        "silhouette_by_k": sil, "k_chosen": int(k_best),
        "nigeria": {k: (None if pd.isna(v) else (v if isinstance(v, str) else float(v)))
                    for k, v in n[["pri_ner_f", "pri_ner_m", "pri_year", "pri_quality", "sec_quality", "lays",
                                   "lays_year", "lays_quality", "lays_2017", "no_formal_2015", "no_formal_2020",
                                   "oos_quality", "cluster", "nearest_peers"]].items()},
    })
    return latest, series, clusters, checks


if __name__ == "__main__":
    latest, series, clusters, checks = build()
    latest.to_csv(OUT / "global_lens_latest.csv", index=False)
    series.to_csv(OUT / "global_lens_series.csv", index=False)
    clusters.to_csv(OUT / "global_lens_clusters.csv", index=False)
    (OUT / "global_lens_checks.json").write_text(json.dumps(checks, indent=2))
    print(json.dumps(checks, indent=2))
