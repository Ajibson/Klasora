import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.maps import choropleth  # noqa: E402
from components.ui import (assumption_chip, card, chip, compact, grid, icon, kpi, num, page_header, source_chip,  # noqa: E402
                           tokens, vintage_chip)

from klasora.model.scores import SUSTAIN  # noqa: E402
from klasora.sustainability import DEFAULTS, RANGES, Rollout, rollout  # noqa: E402

ASSUMED = chip("Assumption-based", "syn", "tune")
tk = tokens()
DEFAULT_STATE = {"su_bpl": DEFAULTS["books_per_learner"], "su_cyc": DEFAULTS["reuse_cycles"],
                 "su_cpb": DEFAULTS["cost_per_book_ngn"], "su_kg": DEFAULTS["kg_per_book"],
                 "su_bud": DEFAULTS["budget_ngn"] / 1e9, "su_top": 10, "su_wd": 1.0, "su_wp": 1.0, "su_wv": 1.0,
                 "su_wf": 0.0}
for k, v in DEFAULT_STATE.items():
    st.session_state.setdefault(k, v)


def reset():
    st.session_state.update(DEFAULT_STATE)


page_header("Sustainability Targeting", [vintage_chip("2021–2022"), assumption_chip("Rollout assumptions"),
                                         chip("SDG 12.5", "gold", "recycling")],
            "Where do sustainability curricula and reusable learning materials do the most good? A 0–100 targeting "
            "score combines dropout risk, resource pressure and learner volume; a rollout model estimates the "
            "resource waste that reusing textbooks avoids.")

ctrl, main = st.columns([1, 2.3], gap="large")
with ctrl:
    with st.container(border=True):
        st.markdown("#### Rollout assumptions")
        st.slider("Textbooks per learner", *RANGES["books_per_learner"], step=1, key="su_bpl", format="%d books")
        st.slider("Reuse cycles per book", *RANGES["reuse_cycles"], step=1, key="su_cyc", format="%d cycles")
        st.slider("Cost per textbook", *RANGES["cost_per_book_ngn"], step=100, key="su_cpb", format="₦%d")
        st.slider("Paper per textbook", *RANGES["kg_per_book"], step=0.05, key="su_kg", format="%.2f kg")
        st.slider("Rollout budget", RANGES["budget_ngn"][0] / 1e9, RANGES["budget_ngn"][1] / 1e9, step=0.5,
                  key="su_bud", format="₦%.1fB")
        st.slider("Targeted states (top N)", 3, 37, step=1, key="su_top")
        with st.expander("Score weights"):
            st.slider("Dropout risk", 0.0, 2.0, step=0.25, key="su_wd")
            st.slider("Resource pressure", 0.0, 2.0, step=0.25, key="su_wp")
            st.slider("Learner volume", 0.0, 2.0, step=0.25, key="su_wv")
            st.slider("Flood exposure (optional)", 0.0, 2.0, step=0.25, key="su_wf",
                      help="Off by default. Share of LGAs at high flood risk (NIHSA 2026 Annual Flood Outlook).")
        st.button("Reset defaults", icon=":material/restart_alt:", on_click=reset, width="stretch")
        st.caption("No official textbook price or weight was obtainable: these are labelled assumptions, also listed "
                   "in the README.")

r = Rollout(budget_ngn=st.session_state.su_bud * 1e9, books_per_learner=st.session_state.su_bpl,
            reuse_cycles=st.session_state.su_cyc, cost_per_book_ngn=st.session_state.su_cpb,
            kg_per_book=st.session_state.su_kg, top_n=st.session_state.su_top, w_dropout=st.session_state.su_wd,
            w_pressure=st.session_state.su_wp, w_volume=st.session_state.su_wv, w_flood=st.session_state.su_wf)
try:
    t, m = rollout(r)
except ValueError as e:
    main.error(str(e))
    st.stop()
tg, ev = m["targeted"], m["even"]

with main:
    grid([
        kpi("Learners reached", compact(tg["learners_reached"]), "school", glow=True,
            note=f"top {r.top_n} states, first cycle · {num(tg['learners_served_all_cycles'])} over "
                 f"{r.reuse_cycles:.0f} cycles", foot=[ASSUMED]),
        kpi("Textbooks not newly printed", compact(tg["textbooks_not_printed"]), "menu_book", small=True,
            note="reused by later cohorts instead of reprinted", foot=[ASSUMED]),
        kpi("Paper & cost avoided", f"₦{tg['cost_avoided_ngn'] / 1e9:,.2f}B", "recycling", small=True,
            note=f"{tg['paper_avoided_tonnes']:,.0f} t of paper", foot=[ASSUMED]),
        kpi("Cost per learner per cycle", f"₦{tg['cost_per_learner_per_cycle_ngn']:,.0f}" if tg[
            "cost_per_learner_per_cycle_ngn"] else "–", "payments", small=True,
            note=f"₦{tg['cost_ngn'] / 1e9:,.2f}B spent", foot=[ASSUMED]),
    ], cols=4)

    st.markdown("#### Targeting score across Nigeria (0–100)")
    hover = t.assign(drop=t["completion_drop_pp"].round(0).astype(int).astype(str) + " pts",
                     gpi=t["pry_gpi"].round(2).astype(str), tgt=t["learners_targeted"].map(num))
    mc, lc = st.columns([1.5, 1], gap="medium")
    with mc:
        st.plotly_chart(choropleth(hover, "score", "state", "Targeting score", fmt=".0f", height=400,
                                   hover_cols={"drop": "Completion drop", "gpi": "Girls/boy primary",
                                               "tgt": "Learners targeted"}),
                        width="stretch", config={"displayModeBar": False})
    with lc:
        top = t.head(10)
        st.html('<div class="k-card" style="padding:8px 16px">' + "".join(
            f'<div class="k-rank" style="padding:8px 0"><span class="n">{i:02d}</span><span class="name">{row.unit_name}'
            f'</span><span class="ratio">{row.score:.0f}</span><span class="meta">girls/boy {row.pry_gpi:.2f} · '
            f'{num(row.learners_targeted)} learners</span></div>' for i, row in enumerate(top.itertuples(), 1))
            + "</div>")

st.markdown("#### Why this place?")
w1, w2 = st.columns([1.1, 1], gap="large")
with w1:
    pick = st.selectbox("State", list(t["unit_name"]), index=0, key="su_pick")
    row = t[t["unit_name"] == pick].iloc[0]
    parts = [("dropout", "#E05252"), ("pressure", "#F5B544"), ("volume", "#4CBCAF"), ("flood", "#C3C0FF")]
    fig = go.Figure()
    for k, c in parts:
        if row[f"pts_{k}"] > 0:
            fig.add_bar(y=[pick], x=[row[f"pts_{k}"]], orientation="h", name=SUSTAIN[k][0], marker_color=c,
                        text=f"{SUSTAIN[k][0]} +{row[f'pts_{k}']:.0f}", textposition="inside",
                        hovertemplate=f"{SUSTAIN[k][0]}: +%{{x:.1f}} pts<extra></extra>")
    fig.update_layout(barmode="stack", height=120, margin=dict(l=0, r=0, t=0, b=0), showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      xaxis=dict(range=[0, 100], color=tk["muted"], gridcolor=tk["line"]), yaxis=dict(visible=False),
                      font=dict(color="#0B1220"))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    card(f"""<div class="k-eyebrow">{icon('track_changes')} {pick} · {row['score']:.0f} / 100</div>
<p style="margin:8px 0 4px 0"><b>Dropout risk +{row['pts_dropout']:.0f}</b>: completion falls {row['completion_drop_pp']:.0f}
pts from primary to JSS; {row['jss_oos_rate_pct']:.0f}% of 12–14-year-olds out of school; girls per boy
{row['pry_gpi']:.2f} (primary).</p>
<p style="margin:0 0 4px 0"><b>Resource pressure +{row['pts_pressure']:.0f}</b>: {row['ltr']:.0f} learners per teacher,
{row['lcr']:.0f} per classroom; {row['textbook_gap']:.0%} of JSS learners without a Basic Science textbook.</p>
<p style="margin:0"><b>Learner volume +{row['pts_volume']:.0f}</b>: {num(row['basic_enrol'])} public primary and JSS
learners; each reusable set serves several cohorts.</p>""")
with w2:
    st.markdown("**Targeted rollout vs spread evenly** (same budget)")
    gain = m["targeting_gain"]
    card(f"""<div class="k-mono" style="font-size:38px;font-weight:600;color:var(--k-gold)">{'+' if gain and gain >= 0 else ''}{(gain or 0):.0%}</div>
<div class="k-note" style="margin-bottom:12px">score-weighted reach of targeting the top {r.top_n} states vs splitting the
budget equally across all 37</div>
<div style="display:flex;justify-content:space-between"><span>Targeted · learners</span><span class="k-mono">{num(tg['learners_reached'])} in {tg['states_reached']} states</span></div>
<div style="display:flex;justify-content:space-between"><span>Even · learners</span><span class="k-mono">{num(ev['learners_reached'])} in {ev['states_reached']} states</span></div>
<div style="display:flex;justify-content:space-between"><span>Targeted · score-weighted reach</span><span class="k-mono">{num(tg['score_weighted_reach'])}</span></div>
<div style="display:flex;justify-content:space-between"><span>Even · score-weighted reach</span><span class="k-mono">{num(ev['score_weighted_reach'])}</span></div>
<p class="k-note" style="margin-top:10px">Both reach the same number of learners and avoid the same paper; targeting puts
them where dropout risk, pressure and volume are highest.</p>""", glow=True)

with st.expander("Full ranking, components and method"):
    show = t.rename(columns={"unit_name": "State", "score": "Score", "c_dropout": "Dropout risk",
                             "c_pressure": "Resource pressure", "c_volume": "Learner volume",
                             "c_flood": "Flood exposure", "pry_gpi": "Girls/boy primary", "jss_gpi": "Girls/boy JSS",
                             "learners_targeted": "Learners (targeted)", "learners_even": "Learners (even)"})
    st.dataframe(show[["State", "Score", "Dropout risk", "Resource pressure", "Learner volume", "Flood exposure",
                       "Girls/boy primary", "Girls/boy JSS", "Learners (targeted)", "Learners (even)"]],
                 hide_index=True, width="stretch",
                 column_config={c: st.column_config.ProgressColumn(c, min_value=0.0, max_value=1.0, format="%.2f")
                                for c in ["Dropout risk", "Resource pressure", "Learner volume", "Flood exposure"]}
                 | {"Score": st.column_config.NumberColumn(format="%.0f"),
                    "Girls/boy primary": st.column_config.NumberColumn(format="%.2f"),
                    "Girls/boy JSS": st.column_config.NumberColumn(format="%.2f")})
    st.markdown("Each component is the average percentile across the 37 states of its inputs: **dropout risk** = "
                "completion drop, JSS out-of-school rate, gender gap; **resource pressure** = learners per teacher, "
                "per classroom, learners without a Basic Science textbook; **learner volume** = public primary + JSS "
                "enrolment scaled to the largest state. Learners reached = budget ÷ (books per learner × cost per "
                "book); targeted states share them in proportion to score × enrolment, capped at half their "
                "enrolment. Textbooks not printed = learners × books per learner × (cycles − 1).")
    st.html(f'{source_chip("MICS 2021")} {source_chip("UBEC Digest 2022")} {source_chip("NIHSA 2026 (optional)")}')
