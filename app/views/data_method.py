import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.ui import (STATIC, assumption_chip, card, grid, icon, kpi, modelled_chip, naira_m, num,  # noqa: E402,F401
                           page_header, vintage_chip)

from klasora.config import PARAMS  # noqa: E402
from klasora.impact.metrics import METRIC_DEFINITIONS  # noqa: E402
from klasora.optimiser.scenarios import ScenarioInput, baseline_comparison, run_scenario  # noqa: E402

STATUS = {"SOURCED": "🟢 Sourced", "TO_VERIFY": "🟡 Citation pending", "ASSUMPTION": "🟠 Assumption",
          "PLACEHOLDER": "🔴 Placeholder"}

page_header("Data and Method", [vintage_chip("2021–2026"), assumption_chip(), modelled_chip("LGA layer modelled")],
            "How every number is produced, where the data come from, and what is real, proxy, modelled or assumed.")

st.markdown("#### How Klasora works")
tabs = st.tabs(["01 · Data", "02 · Model", "03 · Optimiser", "04 · Validation", "05 · Global context"])
with tabs[0]:
    st.markdown("""
Harmonises **UBEC's 2022 Digest** (public primary enrolment, teachers, classrooms, schools and the 6–11 population, all
37 states, transcribed page by page) with **MICS 2021** primary out-of-school rates. Out-of-school counts are
rate × population (8.78M; MICS publishes 8.98M). A **modelled LGA layer** downscales state totals to 774 LGAs using
GRID3 school locations and HDX population data.""")
with tabs[1]:
    st.markdown("""
For every state or LGA: teachers needed to bring current learners to the **1:35 policy norm**, teachers and classrooms
**above** what current learners need (idle capacity), and gaps if every out-of-school child enrolled. At national level
this reproduces **UBEC's published shortage of 194,876 exactly**.""")
with tabs[2]:
    st.markdown("""
A mixed-integer linear programme (HiGHS via SciPy) chooses **new teachers, new classrooms and within-state teacher
redeployment** to maximise places for out-of-school children plus (weighted) learners brought to 35:1, within the
budget and policy caps. **Every place needs both a classroom seat and a teacher.** The AI assistant gets its figures by
calling this optimiser and the data tools; any number in an answer that no tool produced is flagged for review.""")
with tabs[3]:
    st.markdown("""
- Every constraint is checked in tests and in notebook 04; solves take 0.03–0.6 s.
- Klasora is compared with **proportional** and **biggest-need-first** allocation given the same resources.
- Notebook 05 varies every assumption: Klasora's weighted-impact advantage stays positive in all 18 runs.
- Recorded AI answers are re-checked: any number not produced by a tool is flagged.""")
with tabs[4]:
    import plotly.graph_objects as go
    from components.ui import tokens
    from klasora.config import PROCESSED_DIR
    w = pd.read_csv(PROCESSED_DIR / "global_wdi.csv")
    tk = tokens()
    colors = {"World": tk["ink"], "South Asia": "#4CBCAF", "Lower-middle income": "#C3C0FF",
              "Sub-Saharan Africa": "#F5B544"}
    g1, g2 = st.columns([1.6, 1], gap="large")
    with g1:
        st.markdown("**Lower-secondary completion: Sub-Saharan Africa is furthest behind**")
        ls = w[(w["indicator_code"] == "SE.SEC.CMPT.LO.ZS") & (w["country_code"] != "NGA")]
        fig = go.Figure()
        for area, c in colors.items():
            d = ls[ls["area"] == area]
            fig.add_scatter(x=d["year"], y=d["value"], mode="lines", line=dict(color=c, width=2.5 if area ==
                            "Sub-Saharan Africa" else 1.8), name=area,
                            hovertemplate=area + " %{x}: %{y:.1f}%<extra></extra>")
            last = d.iloc[-1]
            fig.add_annotation(x=last["year"], y=last["value"], text=f"{area} {last['value']:.0f}%", showarrow=False,
                               xanchor="left", xshift=6, font=dict(color=c, size=12))
        fig.add_scatter(x=[2021], y=[68], mode="markers", marker=dict(size=10, color="#E05252", symbol="diamond"),
                        name="Nigeria (MICS 2021)", hovertemplate="Nigeria, MICS 2021 household survey: 68%<extra></extra>")
        fig.add_annotation(x=2021, y=68, text="Nigeria 68% (MICS 2021)", showarrow=False, yshift=-16,
                           font=dict(color="#E05252", size=12))
        fig.update_layout(height=360, showlegend=False, margin=dict(l=0, r=150, t=10, b=0),
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          xaxis=dict(color=tk["muted"], showgrid=False), yaxis=dict(color=tk["muted"], range=[20, 100],
                          gridcolor=tk["line"], ticksuffix="%"))
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    with g2:
        st.markdown("**Learning poverty, 2019**")
        lp = w[(w["indicator_code"] == "SE.LPV.PRIM") & (w["year"] == 2019)].sort_values("value")
        fig2 = go.Figure(go.Bar(x=lp["value"], y=lp["area"], orientation="h", marker_cornerradius=4,
                                marker_color=[colors.get(a, tk["ink"]) for a in lp["area"]],
                                text=[f"{v:.0f}%" for v in lp["value"]], textposition="outside",
                                hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
        fig2.update_layout(height=260, margin=dict(l=0, r=40, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)",
                           plot_bgcolor="rgba(0,0,0,0)", xaxis=dict(visible=False, range=[0, 100]),
                           yaxis=dict(color=tk["ink"]), font=dict(color=tk["ink"]))
        st.plotly_chart(fig2, width="stretch", config={"displayModeBar": False})
        st.caption("Share of 10-year-olds unable to read and understand a simple text. In Nigeria, MICS 2021 finds "
                   "only 27% of children aged 7–14 have foundational reading.")
    st.caption("Source: World Bank WDI (CC BY 4.0), regional aggregates. Nigeria's WDI completion series ends in 2010, "
               "so the Nigeria point uses MICS 2021 (household survey), which is not strictly comparable. "
               "Full analysis: notebooks/00_global_context.ipynb.")

left, right = st.columns([1.6, 1], gap="large")
with left:
    st.markdown("#### Data sources, vintage & licence")
    st.dataframe(pd.DataFrame([
        ("PROVIDED · gender_edu_gap (net enrolment by sex)", "1990–2021 used", "Track dataset (OWID/UIS)", "Real"),
        ("PROVIDED · out_of_school_children (by sex)", "1970–2019", "Track dataset (OWID/UIS)", "Real · Nigeria absent"),
        ("PROVIDED · learning_adjusted_years (LAYS)", "2010–2020", "Track dataset (OWID/World Bank)", "Real · some carried forward"),
        ("PROVIDED · basic_edu_share (no formal education)", "2015, 2020", "Track dataset (OWID)", "Real"),
        ("World Bank country classification (peer groups)", "2026", "CC BY 4.0", "Real"),
        ("UBEC Digest of Basic Education Statistics (public schools)", "2022", "Government publication", "Real"),
        ("UBEC National Personnel Audit (shortage 194,876)", "2022/23", "Government publication", "Real"),
        ("MICS 2021 out-of-school, completion, foundational learning (UNICEF fact sheets)", "2021", "© UNICEF, cited", "Real"),
        ("NIHSA Annual Flood Outlook (optional layer)", "2026", "Government, cited", "Real"),
        ("World Bank WDI (regional context)", "2000–2024", "CC BY 4.0", "Real"),
        ("HDX COD-AB boundaries · COD-PS population (projections)", "2020 / 2022", "CC BY-IGO", "Real"),
        ("GRID3 Nigeria schools (locations)", "see data/SOURCES.md", "CC BY", "Real"),
        ("geoBoundaries state boundaries", "2022", "CC BY 4.0", "Real"),
        ("LGA learners, teachers, classrooms, out-of-school", "2022 (downscaled)", "MIT · this project", "Modelled"),
        ("TANZANIA · BEST 2022 Regional Data (PO-RALG): government primary schools, enrolment by sex, teachers, "
         "classrooms by region", "2022", "Government publication, cited", "Real · sums equal printed totals"),
        ("TANZANIA · DHS 2022 net primary attendance by region and sex (DHS Program API)", "2022", "DHS terms, cited",
         "Real"),
        ("TANZANIA · HDX COD-PS population by region (2020) · geoBoundaries regions", "2020 / 2019", "CC BY-IGO / CC BY",
         "Real · used for regional shares"),
        ("TANZANIA · out-of-school by region (attendance × population)", "2022", "Derived", "Derived"),
        ("TANZANIA · unit costs in TSh (classroom, teacher)", "–", "Team assumption (press-reported BOOST costs)",
         "Assumption"),
        ("Unit costs; textbook price, weight, reuse cycles", "–", "Team assumption", "Assumption"),
        ("Primary→JSS 'retention' funnel; public enrolment ratios by sex", "2021–2022", "Derived", "Proxy"),
    ], columns=["Dataset", "Vintage", "Licence", "Status"]), hide_index=True, width="stretch",
        column_config={"Dataset": st.column_config.TextColumn(width="large"),
                       "Vintage": st.column_config.TextColumn(width="small")})
    st.markdown("#### Parameters")
    st.dataframe(pd.DataFrame([{"Parameter": p.label, "Value": p.value, "Unit": p.unit, "Status": STATUS[p.status],
                                "Range tested": f"{p.low}–{p.high}" if p.low is not None else "", "Note": p.note}
                               for p in PARAMS.values()]), hide_index=True, width="stretch")
with right:
    card(f"""<div class="k-eyebrow">{icon('fact_check')} Transparency & known limits</div>
<p style="margin:10px 0 6px 0"><b>Real vs. modelled.</b> State figures are published (UBEC 2022, MICS 2021). LGA
figures are modelled from state totals and are illustrative. Unit costs are assumptions: no official classroom cost or
salary scale was obtainable.</p>
<p style="margin:0 0 6px 0"><b>Model limits.</b></p>
<ul style="margin:0;padding-left:18px;color:var(--k-muted)">
<li>Uses 2022 baselines; later recruitment is not reflected.</li>
<li>Does not model insecurity, seasonal access or travel time.</li>
<li>Enrolment uptake is a single assumed share (0.5–0.9 tested).</li>
<li>Several states report enrolment above their 6–11 population; flagged, not altered.</li>
</ul>""")
    st.markdown("#### Data-gap register")
    st.dataframe(pd.DataFrame([
        ("Nigeria absent from provided out-of-school file", "Shown as 'No data in source'; MICS 2021 figure beside it"),
        ("Nigeria primary net enrolment ends 2010; no secondary", "Tagged sparse / missing; in-country data from UBEC"),
        ("Nigeria LAYS 2018 = 2020 (and 19 other countries)", "Tagged carried forward"),
        ("Pre-1990 gender rows (4,482) look modelled", "Excluded"),
        ("61 countries lack a clustering feature", "Left out of clustering, not imputed"),
        ("No cohort retention data", "Completion rates as a labelled proxy"),
    ], columns=["Gap", "Handling"]), hide_index=True, width="stretch")
    with st.expander("Metric definitions"):
        st.dataframe(pd.DataFrame([{"Metric": k, "Definition": v} for k, v in METRIC_DEFINITIONS.items()]),
                     hide_index=True, width="stretch")
