import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json  # noqa: E402
import math  # noqa: E402

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.ui import (SCALE, SCALE_REVERSED, card, chip, grid, icon, kpi, page_header, quality_chip,  # noqa: E402
                           source_chip, tokens)

from klasora.config import PROCESSED_DIR  # noqa: E402
from klasora.global_lens import (INDICATORS, PEER_GROUPS, benchmark, cluster_profiles, clusters,  # noqa: E402
                                 enrolment_by_region, global_trends_summary, gpi_change, latest, lays_by_income,
                                 oos_by_region, peers, series)

PROVIDED = source_chip("Provided dataset · Education Track")
page_header("Global Lens", [PROVIDED, chip("No modelling beyond benchmarking and clustering", "", "rule")],
            "Global trends in access, learning quality, out-of-school children and gender parity, then where a "
            "focus country stands against its peers. Built on the four datasets provided for the track; every figure "
            "shows its year and quality.")

lat = latest()
countries = lat.sort_values("entity")
tk = tokens()
PLOT = dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=tk["ink"], family="Inter"))
NOBAR = {"displayModeBar": False}

# ==== Part 1 · Global trends =====================================================================================
T = global_trends_summary()
st.html(f'<div class="k-eyebrow" style="margin-top:6px">{icon("public")} Part 1 · The world</div>')
st.markdown("### Global trends: progress has stalled, and what remains is concentrated")
grid([kpi("Out-of-school children and youth, world", f"{T['oos_world_last'] / 1e6:.0f}M", "groups",
          note=f"{T['oos_last_year']} · {T['oos_world_change']:+.0%} since {T['oos_first_year']}, but "
               f"{T['oos_change_since_2015']:+.1%} since 2015", small=True),
      kpi("Sub-Saharan Africa's share", f"{T['ssa_share_last']:.0%}", "location_on",
          note=f"up from {T['ssa_share_first']:.0%} in {T['oos_first_year']}; the only region where the number "
               f"grew", small=True, glow=True),
      kpi("Girls ÷ boys, primary net enrolment", f"{T['gpi_world_first']:.2f} → {T['gpi_world_last']:.2f}", "wc",
          note=f"world, {T['oos_first_year']}–{T['gpi_world_last_year']}; low-income countries "
               f"{T['gpi_low_first']:.2f} → {T['gpi_low_last']:.2f}", small=True),
      kpi("Learning gap, high vs low income", f"{T['lays_high'] - T['lays_low']:.1f} yrs", "menu_book",
          note=f"learning-adjusted years {T['lays_high']:.1f} vs {T['lays_low']:.1f} ({T['lays_year']})", small=True)],
     cols=4)

g1, g2 = st.columns([1.25, 1], gap="large")
with g1:
    st.markdown("#### Out-of-school children by region")
    o = oos_by_region()
    order = ["Sub-Saharan Africa", "South Asia", "East Asia and Pacific", "Middle East and North Africa",
             "Latin America and Caribbean", "Europe and Central Asia", "North America"]
    colors = {"Sub-Saharan Africa": "#F5B544", "South Asia": "#E05252", "East Asia and Pacific": "#4CBCAF"}
    fig = go.Figure()
    for r in order:
        d = o[o["region"] == r]
        fig.add_scatter(x=d["year"], y=d["value"] / 1e6, name=r, stackgroup="one", mode="lines",
                        line=dict(width=0.6, color=colors.get(r, tk["s3"] if r != "Middle East and North Africa" else "#8E93A8")),
                        fillcolor=colors.get(r, {"Middle East and North Africa": "rgba(142,147,168,.55)",
                                                 "Latin America and Caribbean": "rgba(142,147,168,.38)",
                                                 "Europe and Central Asia": "rgba(142,147,168,.25)",
                                                 "North America": "rgba(142,147,168,.15)"}.get(r)),
                        hovertemplate=f"{r} %{{x}}: %{{y:.1f}}M<extra></extra>")
    if T["ssa_overtakes_south_asia"]:
        y = T["ssa_overtakes_south_asia"]
        v = o[(o["region"] == "Sub-Saharan Africa") & (o["year"] == y)]["value"].iloc[0] / 1e6
        fig.add_annotation(x=y, y=v, text=f"{y}: Sub-Saharan Africa<br>overtakes South Asia", showarrow=True,
                           arrowcolor=tk["gold"], ax=-110, ay=-50, align="left", font=dict(color=tk["ink"], size=12),
                           bgcolor=tk["s1"], bordercolor=tk["line"])
    fig.update_layout(**PLOT, height=380, margin=dict(l=0, r=0, t=10, b=0),
                      legend=dict(orientation="h", y=-0.15, font=dict(size=11)),
                      xaxis=dict(color=tk["muted"], showgrid=False),
                      yaxis=dict(color=tk["muted"], gridcolor=tk["line"], ticksuffix="M"))
    st.plotly_chart(fig, width="stretch", config=NOBAR, key="gt_oos")
    st.caption(f"Primary and secondary school age, both sexes, {T['oos_first_year']}–{T['oos_last_year']}. The seven "
               f"regions sum exactly to the provided World total. Girls' share of the world total: "
               f"{T['girls_share_first']:.0%} → {T['girls_share_last']:.0%}.")
with g2:
    st.markdown("#### Gender parity: then and now")
    lvl = st.segmented_control("Level", ["Primary", "Secondary"], default="Primary", key="gt_lvl") or "Primary"
    gc = gpi_change(lvl).iloc[::-1]
    gc["label"] = gc["group"] + gc["quality"].map({"sparse": " *", "reported": ""})
    fig = go.Figure()
    for _, r in gc.iterrows():
        fig.add_shape(type="line", x0=r["first"], x1=r["last"], y0=r["label"], y1=r["label"],
                      line=dict(color=tk["line"], width=3))
    fig.add_scatter(x=gc["first"], y=gc["label"], mode="markers", name="First year ≥ 1990",
                    marker=dict(size=9, color=tk["faint"]), customdata=gc["first_year"],
                    hovertemplate="%{y}: %{x:.2f} (%{customdata})<extra></extra>")
    fig.add_scatter(x=gc["last"], y=gc["label"], mode="markers", name="Latest",
                    marker=dict(size=11, color="#F5B544"), customdata=gc["last_year"],
                    hovertemplate="%{y}: %{x:.2f} (%{customdata})<extra></extra>")
    fig.add_vline(x=1, line_dash="dash", line_color=tk["muted"], annotation_text="parity",
                  annotation_font_color=tk["muted"])
    fig.update_layout(**PLOT, height=380, margin=dict(l=0, r=0, t=30, b=0),
                      legend=dict(orientation="h", y=1.1, font=dict(size=11)),
                      xaxis=dict(color=tk["muted"], gridcolor=tk["line"], title=f"Girls ÷ boys, {lvl.lower()} net enrolment"),
                      yaxis=dict(color=tk["ink"]))
    st.plotly_chart(fig, width="stretch", config=NOBAR, key="gt_gpi")
    st.caption("Regions and income groups as provided. * latest year before 2015 (Sub-Saharan Africa primary ends "
               "2009). Gaps close everywhere, but the poorest countries still enrol fewer girls, most at secondary.")

g3, g4 = st.columns([1.25, 1], gap="large")
with g3:
    st.markdown("#### Learning quality: years of real learning by income group")
    lb = lays_by_income()
    inc_order = ["Low income", "Lower middle income", "Upper middle income", "High income"]
    fig = go.Figure()
    for inc in inc_order:
        d = lb[lb["income"] == inc]
        fig.add_box(x=d["lays"], name=inc, boxpoints="all", jitter=0.5, pointpos=0, orientation="h",
                    marker=dict(size=6, color=tk["faint"], opacity=0.6), line=dict(color=tk["muted"], width=1),
                    fillcolor="rgba(245,181,68,.10)", text=d["entity"],
                    hovertemplate="%{text}: %{x:.1f} years<extra></extra>", showlegend=False)
    ng = lb[lb["entity"] == "Nigeria"]
    if not ng.empty:
        fig.add_scatter(x=ng["lays"], y=ng["income"], mode="markers+text", text=["Nigeria"],
                        textposition="top center", textfont=dict(color="#E05252", size=12),
                        marker=dict(size=15, color="#E05252", symbol="diamond"), showlegend=False,
                        hovertemplate="Nigeria: %{x:.2f} years<extra></extra>")
    fig.update_layout(**PLOT, height=330, margin=dict(l=0, r=0, t=10, b=0),
                      xaxis=dict(color=tk["muted"], gridcolor=tk["line"], title="Learning-adjusted years of schooling"),
                      yaxis=dict(color=tk["ink"], categoryorder="array", categoryarray=inc_order))
    st.plotly_chart(fig, width="stretch", config=NOBAR, key="gt_lays")
    st.caption("Each dot is a country's latest provided value (most 2020). Learning-adjusted years = years of school "
               "× how much is actually learned. Nigeria's 2020 value is carried forward from 2018.")
with g4:
    st.markdown("#### Access: secondary school enrolment by region")
    se = enrolment_by_region("Secondary")
    fig = go.Figure()
    for grp in ["World"] + order:
        d = se[se["group"] == grp]
        hi = grp in ("Sub-Saharan Africa", "World")
        fig.add_scatter(x=d["year"], y=d["value"], mode="lines", name=grp,
                        line=dict(width=2.6 if hi else 1.1, color={"Sub-Saharan Africa": "#F5B544", "World": tk["ink"]}
                                  .get(grp, tk["faint"]), dash="dot" if grp == "World" else "solid"),
                        opacity=1 if hi else 0.55, showlegend=hi,
                        hovertemplate=f"{grp} %{{x}}: %{{y:.0f}}%<extra></extra>")
    fig.update_layout(**PLOT, height=330, margin=dict(l=0, r=0, t=10, b=0),
                      legend=dict(orientation="h", y=1.08, font=dict(size=11)),
                      xaxis=dict(color=tk["muted"], showgrid=False),
                      yaxis=dict(color=tk["muted"], gridcolor=tk["line"], ticksuffix="%", rangemode="tozero"))
    st.plotly_chart(fig, width="stretch", config=NOBAR, key="gt_sec")
    st.caption(f"Secondary net enrolment, average of girls and boys. Sub-Saharan Africa {T['sec_ner_ssa']:.0f}% "
               f"({T['sec_ner_ssa_year']}) vs world {T['sec_ner_world']:.0f}% ({T['sec_ner_world_year']}): most "
               "children there never reach secondary school, which is why primary → secondary retention matters. "
               "Grey lines: other regions.")

card(f"""<div class="k-eyebrow">{icon('lightbulb')} What the global trends mean</div>
<p style="margin:8px 0 0 0">The world cut out-of-school numbers by {abs(T['oos_world_change']):.0%} between
{T['oos_first_year']} and {T['oos_last_year']}, but progress has almost stopped since 2015
({T['oos_change_since_2015']:+.1%}). What remains is concentrated: Sub-Saharan Africa now holds
{T['ssa_share_last']:.0%} of the world's out-of-school children and youth, and is the only region where the number grew
({T['ssa_first'] / 1e6:.0f}M → {T['ssa_last'] / 1e6:.0f}M). Girls have reached near parity in enrolment overall, but
not in the poorest countries at secondary level, and children in low-income countries get
{T['lays_high'] - T['lays_low']:.1f} fewer years of real learning. Spreading resources evenly no longer works: the
next gains come from <b>targeting</b> the places where children are still out of school, girls drop out and learning
is lowest. That is what the rest of Klasora does for Nigeria, the largest country in that group.</p>""", glow=True)

# ---- World map: every country, one indicator (provided datasets) ---------------------------------------------------
WORLD = {  # key: (label, column, year column, quality column, higher is better, format)
    "oos_total": ("Out-of-school children and youth", "oos_total", "oos_year", "oos_quality", False, ",.0f"),
    "oos_female_share": ("Girls' share of out-of-school children", "oos_female_share", "oos_year", "oos_quality",
                         False, ".0%"),
    "lays": ("Learning-adjusted years of schooling", "lays", "lays_year", "lays_quality", True, ".1f"),
    "pri_ner": ("Primary net enrolment (%)", "pri_ner", "pri_year", "pri_quality", True, ".0f"),
    "pri_gpi": ("Girls ÷ boys, primary net enrolment", "pri_gpi", "pri_year", "pri_quality", True, ".2f"),
    "sec_ner": ("Secondary net enrolment (%)", "sec_ner", "sec_year", "sec_quality", True, ".0f"),
    "no_formal_2020": ("No formal education, 2020 (%)", "no_formal_2020", None, "no_formal_quality", False, ".0f"),
}
QUAL = {"reported": "Reported", "carried_forward": "Carried forward", "sparse": "Sparse", "missing": "No data in source"}
st.markdown("#### Every country on the provided datasets")
wm_l, wm_r = st.columns([3, 1], vertical_alignment="bottom")
wkey = wm_l.segmented_control("World map indicator", list(WORLD), format_func=lambda k: WORLD[k][0].split(" (")[0],
                              default="oos_total", key="gl_world") or "oos_total"
wm_r.caption("Click a country to make it the focus country below.")
label, col, ycol, qcol, better, wfmt = WORLD[wkey]
w = lat.dropna(subset=[col]).copy()
w["yr"] = (w[ycol].map(lambda v: "" if pd.isna(v) else f"{int(v)}") if ycol else "2020")
w["q"] = w[qcol].map(QUAL).fillna("")
w["txt"] = w[col].map(lambda v: format(v, wfmt))
z = w[col].clip(lower=1).map(math.log10) if wkey == "oos_total" else w[col]
scale = SCALE_REVERSED if better else SCALE  # coral = worse in every layer
wfig = go.Figure(go.Choropleth(
    locations=w["code"], z=z, locationmode="ISO-3", colorscale=[[i / (len(scale) - 1), c] for i, c in enumerate(scale)],
    customdata=w[["entity", "txt", "yr", "q"]].to_numpy(), marker_line_color=tk["bg"], marker_line_width=0.4,
    hovertemplate="<b>%{customdata[0]}</b><br>" + label + ": %{customdata[1]}<br>%{customdata[2]} · %{customdata[3]}"
                  "<extra></extra>",
    colorbar=dict(orientation="h", thickness=8, len=0.5, x=0.5, xanchor="center", y=-0.02, yanchor="top",
                  outlinewidth=0, tickfont=dict(color=tk["muted"], size=11), title=None,
                  **(dict(tickvals=[3, 4, 5, 6, 7], ticktext=["1k", "10k", "100k", "1M", "10M"])
                     if wkey == "oos_total" else dict(tickformat=wfmt)))))
fc_code = lat.loc[lat["entity"] == st.session_state.get("gl_focus", "Nigeria"), "code"]
if len(fc_code):  # outline the current focus country
    wfig.add_trace(go.Choropleth(locations=fc_code, z=[0], locationmode="ISO-3", showscale=False, hoverinfo="skip",
                                 colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
                                 marker_line_color=tk["gold"], marker_line_width=2.2))
NODATA = "#5B6480" if tk["bg"].upper() == "#0B1220" else "#CFC9BC"  # visible grey: no data in the provided file
wfig.update_geos(projection_type="natural earth", showframe=False, showcoastlines=False, showcountries=True,
                 countrycolor=tk["bg"], showland=True, landcolor=NODATA, bgcolor="rgba(0,0,0,0)",
                 lataxis_range=[-58, 85])
wfig.update_layout(**PLOT, height=460, margin=dict(l=0, r=0, t=0, b=40), dragmode=False)
ev = st.plotly_chart(wfig, width="stretch", config=NOBAR, key="gl_worldmap", on_select="rerun",
                     selection_mode="points")
try:
    pts = ev["selection"]["points"]
except (TypeError, KeyError):
    pts = []
if pts:
    code = pts[0].get("location")
    hit = lat.loc[lat["code"] == code, "entity"]
    if len(hit) and st.session_state.get("gl_world_last") != code:
        st.session_state["gl_world_last"] = code
        st.session_state["gl_focus"] = hit.iloc[0]
        st.rerun()
missing = len(lat) - len(w)
st.caption(f"{len(w)} of {len(lat)} countries have a value: each country's latest provided year, which can be old "
           f"(hover for the year and quality tag). {missing} are grey: no data in the provided file, never filled in."
           + (" Out-of-school counts use a log colour scale." if wkey == "oos_total" else "")
           + (" Nigeria is absent from the provided out-of-school file." if wkey.startswith("oos") else ""))

# ==== Part 2 · Focus country ======================================================================================
st.html(f'<div class="k-eyebrow" style="margin-top:28px">{icon("flag")} Part 2 · Where a country stands</div>')
f1, f2 = st.columns([1, 2])
st.session_state.setdefault("gl_focus", "Nigeria")
focus = f1.selectbox("Focus country", countries["entity"],
                     key="gl_focus")
group = f2.segmented_control("Peer group", list(PEER_GROUPS), default="Sub-Saharan Africa", key="gl_group") \
    or "Sub-Saharan Africa"
fc = lat[lat["entity"] == focus].iloc[0]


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
