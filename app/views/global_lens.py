import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json  # noqa: E402

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.ui import card, chip, grid, icon, page_header, quality_chip, source_chip, tokens  # noqa: E402

from klasora.config import PROCESSED_DIR  # noqa: E402
from klasora.global_lens import (INDICATORS, PEER_GROUPS, benchmark, cluster_profiles, clusters,  # noqa: E402
                                 latest, peers, series)

PROVIDED = source_chip("Provided dataset · Education Track")
page_header("Global Lens", [PROVIDED, chip("No modelling beyond benchmarking and clustering", "", "rule")],
            "Where does Nigeria stand on access, learning, out-of-school children and gender parity, against "
            "its peers? Built on the four datasets provided for the track; every figure shows its year and quality.")

lat = latest()
countries = lat.sort_values("entity")
f1, f2 = st.columns([1, 2])
focus = f1.selectbox("Focus country", countries["entity"], index=int((countries["entity"] == "Nigeria").values.argmax()),
                     key="gl_focus")
group = f2.segmented_control("Peer group", list(PEER_GROUPS), default="Sub-Saharan Africa", key="gl_group") \
    or "Sub-Saharan Africa"
fc = lat[lat["entity"] == focus].iloc[0]
tk = tokens()


def value_fmt(v, unit):
    if v is None:
        return "–"
    return {"years": f"{v:.1f} yrs", "%": f"{v:.0f}%", "ratio": f"{v:.2f}", "pts": f"{v:+.1f} pts",
            "share": f"{v:.0%}"}[unit]


def bench_card(ind: str, note: str = "") -> str:
    b = benchmark(focus, group, ind)
    q = quality_chip(b["quality"], b["year"])
    yr = f" ({b['year']})" if b["year"] else ""
    if b["value"] is None:
        body = f'<div class="k-val sm">No data</div><div class="k-note">{note or "Not in the provided file."}</div>'
    else:
        med = value_fmt(b["peer_median"], b["unit"])
        worse = b.get("share_of_peers_doing_worse")
        body = (f'<div class="k-val sm">{value_fmt(b["value"], b["unit"])}</div>'
                f'<div class="k-note">{focus}{yr} · {group} median <b class="k-mono">{med}</b> '
                f'(n={b["peers_with_data"]})'
                + (f' · better than <b class="k-mono">{worse:.0%}</b> of peers' if worse is not None else "")
                + (f"<br>{note}" if note else "") + "</div>")
    return (f'<div class="k-card k-kpi"><h4><span>{b["indicator"]}</span></h4>{body}'
            f'<div class="k-foot">{q}{PROVIDED}</div></div>')


st.markdown("#### Benchmarks against the peer group")
nf_note = ""
if not pd.isna(fc.get("no_formal_2015")) and not pd.isna(fc.get("no_formal_2020")):
    nf_note = f"2015 → 2020: {fc['no_formal_2015']:.0f}% → {fc['no_formal_2020']:.0f}%"
lays_note = ""
if fc.get("lays_quality") == "carried_forward":
    lays_note = f"2020 value identical to 2018 (carried forward); 2017 was {fc['lays_2017']:.2f}." \
        if not pd.isna(fc.get("lays_2017")) else "Latest value identical to the previous year (carried forward)."
grid([bench_card("lays", lays_note), bench_card("no_formal_2020", nf_note), bench_card("pri_gpi"),
      bench_card("pri_ner"), bench_card("sec_ner", "Nigeria has no secondary net enrolment series in the provided "
                                                    "file. In-country retention uses MICS 2021 (Retention and Gender)."
      if focus == "Nigeria" else ""),
      bench_card("oos_female_share", "Nigeria is absent from the provided out-of-school file. UNICEF/MICS 2021: "
                                     "8.98M primary-age children out of school (external, different method)."
      if focus == "Nigeria" else "")], cols=3)

# --- Peer distribution strip for the selected indicator ------------------------------------------
st.markdown("#### Where the focus country sits among its peers")
ind = st.segmented_control("Indicator", ["lays", "no_formal_2020", "pri_ner", "pri_gpi", "sec_ner"],
                           format_func=lambda k: INDICATORS[k][0].split(" (")[0], default="lays", key="gl_ind") or "lays"
pp = peers(group).dropna(subset=[ind]).sort_values(ind)
fig = go.Figure()
fig.add_scatter(x=pp[ind], y=[0] * len(pp), mode="markers", text=pp["entity"],
                marker=dict(size=11, color=tk["faint"], opacity=0.55, line=dict(width=1, color=tk["bg"])),
                hovertemplate="%{text}: %{x:.2f}<extra></extra>", name="Peers")
if not pd.isna(fc.get(ind)):
    fig.add_scatter(x=[fc[ind]], y=[0], mode="markers+text", text=[focus], textposition="top center",
                    textfont=dict(color="#E05252", size=13), marker=dict(size=17, color="#E05252", symbol="diamond"),
                    hovertemplate=f"{focus}: %{{x:.2f}}<extra></extra>", name=focus)
med = pp[ind].median()
fig.add_vline(x=med, line_dash="dash", line_color=tk["muted"], annotation_text=f"median {med:.2f}",
              annotation_font_color=tk["muted"])
fig.update_layout(height=170, margin=dict(l=0, r=0, t=30, b=0), showlegend=False, paper_bgcolor="rgba(0,0,0,0)",
                  plot_bgcolor="rgba(0,0,0,0)", yaxis=dict(visible=False, range=[-1, 1.2]),
                  xaxis=dict(color=tk["muted"], gridcolor=tk["line"], title=INDICATORS[ind][0]))
st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
st.caption(f"{len(pp)} {group} countries with data. Each dot is one country (latest year ≥ 1990; see quality tags).")

# --- Trends: gender gap and out-of-school ---------------------------------------------------------
t1, t2 = st.columns(2, gap="large")
s = series()
with t1:
    st.markdown("#### Primary net enrolment, girls vs boys")
    fs = s[(s["entity"] == focus) & s["indicator"].str.startswith("Primary net enrolment")]
    agg_name = {"Sub-Saharan Africa": "Sub-Saharan Africa (WB)", "Low income": "Low-income countries",
                "Lower-middle income": "Lower-middle-income countries"}.get(group)
    ag = s[(s["entity"] == agg_name) & s["indicator"].str.startswith("Primary net enrolment")] if agg_name else s.iloc[0:0]
    fig = go.Figure()
    for d, who, dash in [(fs, focus, "solid"), (ag, agg_name or "", "dot")]:
        for sex, c in [("female", "#F5B544"), ("male", "#4CBCAF")]:
            x = d[d["indicator"].str.endswith(sex)]
            if len(x):
                fig.add_scatter(x=x["year"], y=x["value"], mode="lines+markers" if who == focus else "lines",
                                line=dict(color=c, dash=dash, width=2.2 if who == focus else 1.4), marker=dict(size=5),
                                name=f"{who} · {'girls' if sex == 'female' else 'boys'}",
                                hovertemplate=f"{who} {sex} %{{x}}: %{{y:.1f}}%<extra></extra>")
    fig.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h", y=-0.2, font=dict(color=tk["ink"])),
                      xaxis=dict(color=tk["muted"], showgrid=False), yaxis=dict(color=tk["muted"], gridcolor=tk["line"],
                                                                                 ticksuffix="%"))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption("Solid: focus country. Dotted: provided peer aggregate (where one exists). Rows before 1990 excluded.")
with t2:
    st.markdown("#### Out-of-school children and youth")
    near = [c for c in str(fc.get("nearest_peers", "")).split(",") if c]
    show = [focus] + list(lat[lat["code"].isin(near)]["entity"])[:4]
    rows = []
    for e in show:
        d = s[(s["entity"] == e) & s["indicator"].str.startswith("Out-of-school")]
        if d.empty:
            rows.append(f'<div class="k-rank"><span class="n">{icon("block")}</span><span class="name">{e}</span>'
                        f'<span class="ratio">–</span><span class="meta">{quality_chip("missing")} '
                        + ("UNICEF/MICS 2021 estimates 8.98M primary-age children out of school (external)."
                           if e == "Nigeria" else "") + "</span></div>")
            continue
        tot = d.groupby("year")["value"].sum().sort_index()
        first_y = tot.index[tot.index >= 2010].min() if (tot.index >= 2010).any() else tot.index.min()
        last_y = tot.index.max()
        chg = (tot[last_y] / tot[first_y] - 1) if tot[first_y] else None
        q = "sparse" if last_y < 2015 else "reported"
        rows.append(f'<div class="k-rank"><span class="n">{icon("groups")}</span><span class="name">{e}</span>'
                    f'<span class="ratio">{tot[last_y] / 1e6:.2f}M</span><span class="meta">{quality_chip(q, int(last_y))} '
                    f'{int(first_y)} → {int(last_y)}: '
                    + (f"{chg:+.0%}" if chg is not None else "–") + "</span></div>")
    card("".join(rows))
    st.caption("Focus country plus its nearest peers from the clustering. Primary + secondary school age, both sexes.")

# --- Clusters -------------------------------------------------------------------------------------
st.markdown("#### Country clusters (k-means on four indicators)")
c1, c2 = st.columns([1.5, 1], gap="large")
prof = cluster_profiles()
with c1:
    st.dataframe(prof.rename(columns={"cluster": "Cluster", "countries": "Countries", "lays": "LAYS (median)",
                                      "no_formal_2020": "No formal educ. % (median)", "pri_ner": "Primary NER % (median)",
                                      "pri_gpi": "Primary GPI (median)", "examples": "Examples"}),
                 hide_index=True, width="stretch",
                 column_config={"LAYS (median)": st.column_config.NumberColumn(format="%.1f"),
                                "Primary NER % (median)": st.column_config.NumberColumn(format="%.0f"),
                                "Primary GPI (median)": st.column_config.NumberColumn(format="%.2f")})
    chk = json.loads((PROCESSED_DIR / "global_lens_checks.json").read_text())
    st.caption(f"Features: learning-adjusted years, no formal education (2020), primary net enrolment, primary gender "
               f"parity, standardised. {chk['clustered_countries']} countries with all four features; "
               f"{chk['excluded_from_clustering_incomplete']} left out rather than imputed. k = {chk['k_chosen']} chosen by "
               f"silhouette ({', '.join(f'k={k}: {v:.3f}' for k, v in chk['silhouette_by_k'].items())}).")
with c2:
    cl = clusters()
    me = cl[cl["entity"] == focus]
    if me.empty:
        card(f"<b>{focus}</b> is not clustered: it lacks at least one of the four features in the provided files.")
    else:
        m = me.iloc[0]
        peer_names = ", ".join(lat[lat["code"].isin(str(m["nearest_peers"]).split(","))]["entity"])
        card(f"""<div class="k-eyebrow">{icon('hub')} {focus} · cluster {int(m['cluster'])} of {len(prof)}</div>
<h3 style="font-family:'Plus Jakarta Sans';margin:8px 0">Nearest peers: {peer_names}.</h3>
<p style="color:var(--k-muted);margin:0">Clusters are numbered from lowest to highest learning-adjusted schooling.
Nearest peers are the closest countries on the four standardised indicators: useful comparators for policy and
evidence, not a prediction.</p>""", glow=True)

# --- Takeaway ---------------------------------------------------------------------------------------
if focus == "Nigeria":
    b_l = benchmark("Nigeria", "Sub-Saharan Africa", "lays")
    b_lm = benchmark("Nigeria", "Lower-middle income", "lays")
    b_g = benchmark("Nigeria", "Sub-Saharan Africa", "pri_gpi")
    card(f"""<div class="k-eyebrow">{icon('lightbulb')} What this means for Nigeria</div>
<p style="margin:8px 0 0 0">Nigeria's learning-adjusted schooling ({b_l['value']:.1f} years, carried forward from 2018)
is about the Sub-Saharan median ({b_l['peer_median']:.1f}) but {abs(b_lm['gap_to_median']):.1f} years below the
lower-middle-income median, its own income group. Its gender gap is the sharper signal: girls' primary net enrolment
was {b_g['value']:.2f} of boys' in 2010, below {1 - b_g['share_of_peers_doing_worse']:.0%} of Sub-Saharan peers. The
provided files have no Nigerian secondary or out-of-school series, so Klasora's in-country retention, gender and
out-of-school analysis uses UBEC 2022 and MICS 2021 instead (Retention and Gender).</p>""")
