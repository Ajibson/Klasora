import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.maps import choropleth  # noqa: E402
from components.ui import (assumption_chip, chip, compact, grid, icon, kpi, num, page_header, source_chip,  # noqa: E402
                           vintage_chip)

from klasora.model.scores import SUSTAIN  # noqa: E402
from klasora.config import PARAMS  # noqa: E402
from klasora.sustainability import DEFAULTS, RANGES, Curriculum, Rollout, curriculum_rollout, rollout  # noqa: E402

ASSUMED = chip("Assumption-based", "syn", "tune")
PART_COLOURS = {"dropout": "#E05252", "pressure": "#F5B544", "volume": "#4CBCAF", "flood": "#C3C0FF"}
DEFAULT_STATE = {"su_bpl": DEFAULTS["books_per_learner"], "su_cyc": DEFAULTS["reuse_cycles"],
                 "su_cpb": DEFAULTS["cost_per_book_ngn"], "su_kg": DEFAULTS["kg_per_book"],
                 "su_bud": DEFAULTS["budget_ngn"] / 1e9, "su_top": 10, "su_wd": 1.0, "su_wp": 1.0, "su_wv": 1.0,
                 "su_wf": 0.0, "su_cbud": 0.5, "su_kit": int(PARAMS["kit_cost"].value * 1e3),
                 "su_train": int(PARAMS["kit_training_cost"].value * 1e3), "su_kl": int(PARAMS["kit_learners"].value),
                 "su_ky": int(PARAMS["kit_reuse_years"].value)}
for k, v in DEFAULT_STATE.items():
    st.session_state.setdefault(k, v)


def reset():
    st.session_state.update(DEFAULT_STATE)


page_header("Sustainability Targeting", [vintage_chip("2021–2022"), assumption_chip("Rollout assumptions"),
                                         chip("SDG 12.5 · reuse", "gold", "recycling"),
                                         chip("SDG 12.8 · sustainability education", "gold", "school")],
            "Where do sustainability curricula (SDG 12.8) and reusable learning materials (SDG 12.5) do the most "
            "good? A 0–100 targeting "
            "score combines dropout risk, resource pressure and learner volume; a rollout model estimates the "
            "resource waste that reusing textbooks avoids.")

# Layout: a fixed filter rail on the left; all results in one column on the right.
st.html("""<span class="k-su-anchor"></span><style>
div[data-testid="stHorizontalBlock"]:has(> div[data-testid="stColumn"] .k-rail-anchor) { align-items: flex-start; }
div[data-testid="stColumn"]:has(> div .k-rail-anchor) {
  position: sticky; top: 4.2rem; align-self: flex-start; max-height: calc(100vh - 5.2rem); overflow-y: auto;
  overscroll-behavior: contain; padding-right: 4px;
}
.block-container { padding-bottom: 1rem !important; }
.k-sec-title { font-family:'Plus Jakarta Sans',sans-serif; font-size: 20px; font-weight: 700; margin: 0; color: var(--k-ink); }
.k-sec-sub { color: var(--k-muted); font-size: 14px; margin: 2px 0 6px 0; }
.k-stack { display:flex; height: 34px; border-radius: 8px; overflow:hidden; border: 1px solid var(--k-line); }
.k-stack div { display:flex; align-items:center; justify-content:center; font-size: 12.5px; font-weight: 600;
               color: #0B1220; white-space: nowrap; overflow: hidden; }
.k-drv { padding: 9px 0; border-bottom: 1px solid var(--k-line); }
.k-drv:last-child { border-bottom: none; }
.k-drv .h { display:flex; justify-content:space-between; gap: 10px; font-size: 15px; color: var(--k-ink); }
.k-drv .h span { font-family:'JetBrains Mono',monospace; font-weight: 600; }
.k-drv .d { color: var(--k-muted); font-size: 13.5px; margin-top: 2px; }
.k-legend { display:flex; gap: 14px; flex-wrap: wrap; font-size: 12.5px; color: var(--k-muted); margin-top: 6px; }
.k-legend i { display:inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 5px; vertical-align: -1px; }
.k-row { display:flex; justify-content:space-between; gap: 12px; padding: 7px 0; border-bottom: 1px solid var(--k-line); }
.k-row:last-child { border-bottom: none; }
.k-row span:last-child { font-family:'JetBrains Mono',monospace; color: var(--k-ink); text-align: right; white-space: nowrap; }
@media (max-width: 1100px) { div[data-testid="stColumn"]:has(> div .k-rail-anchor) { position: static; max-height: none; } }
</style>""")

rail, main = st.columns([1.22, 3], gap="large")
with rail:
    st.html('<span class="k-rail-anchor"></span>')
    with st.container(border=True):
        st.markdown("**Filters**")
        t_cur, t_roll, t_w = st.tabs(["Curriculum", "Books", "Focus"])
        with t_cur:
            st.slider("Curriculum budget", 0.0, 5.0, step=0.1, key="su_cbud", format="₦%.1fB",
                      help="Sustainability curriculum (SDG 12.8): a class kit of reusable readers and a teacher guide, "
                           "plus training for the teacher who uses it.")
            st.slider("Kit cost per class", 120, 350, step=10, key="su_kit", format="₦%dk")
            st.slider("Teacher training per class", 20, 150, step=5, key="su_train", format="₦%dk")
            st.slider("Learners per kit", 35, 50, step=1, key="su_kl", format="%d learners")
            st.slider("Years a kit stays in use", 3, 5, step=1, key="su_ky", format="%d years")
        with t_roll:
            st.slider("Textbook budget", RANGES["budget_ngn"][0] / 1e9, RANGES["budget_ngn"][1] / 1e9, step=0.5,
                      key="su_bud", format="₦%.1fB")
            st.slider("Textbooks per learner", *RANGES["books_per_learner"], step=1, key="su_bpl", format="%d books")
            st.slider("Reuse cycles per book", *RANGES["reuse_cycles"], step=1, key="su_cyc", format="%d cycles")
            st.slider("Cost per textbook", *RANGES["cost_per_book_ngn"], step=100, key="su_cpb", format="₦%d")
            st.slider("Paper per textbook", *RANGES["kg_per_book"], step=0.05, key="su_kg", format="%.2f kg")
        with t_w:
            st.slider("Targeted states (top N)", 3, 37, step=1, key="su_top",
                      help="Both levers go to the same top-N states by targeting score.")
            st.slider("Dropout risk", 0.0, 2.0, step=0.25, key="su_wd")
            st.slider("Resource pressure", 0.0, 2.0, step=0.25, key="su_wp")
            st.slider("Learner volume", 0.0, 2.0, step=0.25, key="su_wv")
            st.slider("Flood exposure (optional)", 0.0, 2.0, step=0.25, key="su_wf",
                      help="Off by default. Share of LGAs at high flood risk (NIHSA 2026 Annual Flood Outlook).")
        st.button("Reset defaults", icon=":material/restart_alt:", on_click=reset, width="stretch")
        st.caption("Kit, training and textbook costs, class size and reuse are labelled assumptions (no official "
                   "figures); see README.")

r = Rollout(budget_ngn=st.session_state.su_bud * 1e9, books_per_learner=st.session_state.su_bpl,
            reuse_cycles=st.session_state.su_cyc, cost_per_book_ngn=st.session_state.su_cpb,
            kg_per_book=st.session_state.su_kg, top_n=st.session_state.su_top, w_dropout=st.session_state.su_wd,
            w_pressure=st.session_state.su_wp, w_volume=st.session_state.su_wv, w_flood=st.session_state.su_wf)
cur = Curriculum(budget_ngn=st.session_state.su_cbud * 1e9, kit_cost_ngn=st.session_state.su_kit * 1e3,
                 training_cost_ngn=st.session_state.su_train * 1e3, learners_per_kit=st.session_state.su_kl,
                 years_in_use=st.session_state.su_ky)
try:
    t, m = rollout(r)
    ct, cm = curriculum_rollout(cur, r)
except ValueError as e:
    main.error(str(e))
    st.stop()
t = t.merge(ct[["unit_name", "classes_targeted", "classes_even"]], on="unit_name", how="left")
tg, ev, cg = m["targeted"], m["even"], cm["targeted"]

with main:
    # ---- 1 · Two levers ---------------------------------------------------------------------------------
    st.html('<p class="k-sec-title" style="margin-bottom:2px">Two levers in the same states</p><p class="k-sec-sub">'
            f'Both go to the top {r.top_n} states by targeting score: a sustainability curriculum to teach '
            '(SDG 12.8) and reusable textbooks to cut waste (SDG 12.5).</p>')
    with st.container(border=True):
        st.html(f'<div class="k-eyebrow">{icon("school")} Sustainability curriculum · SDG 12.8 &nbsp;{ASSUMED}</div>')
        grid([
            kpi("Classes equipped", compact(cg["classes_equipped"]), "co_present", glow=True, small=True,
                note=f"{compact(cg['teachers_trained'])} teachers trained · ₦{cm['cost_per_class_ngn']:,.0f} per class"),
            kpi("Learners taught", compact(cg["learners_per_year"]), "groups", small=True,
                note=f"per year · {compact(cg['learner_years'])} learner-years over {cur.years_in_use:.0f} years"),
            kpi("Cost per learner-year", f"₦{cg['cost_per_learner_year_ngn']:,.0f}" if cg["cost_per_learner_year_ngn"]
                else "–", "payments", small=True, note=f"₦{cg['cost_ngn'] / 1e9:,.2f}B spent"),
            kpi("Readers not reprinted", compact(cg["readers_not_reprinted"]), "recycling", small=True,
                note="kits reused by later classes"),
        ], cols=4)
    st.html(f'<div class="k-eyebrow" style="margin:14px 0 6px 0">{icon("menu_book")} Reusable textbooks · SDG 12.5</div>')
    grid([
        kpi("Learners reached", compact(tg["learners_reached"]), "school", glow=True,
            note=f"top {r.top_n} states, first cycle · {compact(tg['learners_served_all_cycles'])} over "
                 f"{r.reuse_cycles:.0f} cycles", foot=[ASSUMED]),
        kpi("Textbooks not newly printed", compact(tg["textbooks_not_printed"]), "menu_book", small=True,
            note="reused by later cohorts instead of reprinted", foot=[ASSUMED]),
        kpi("Paper & cost avoided", f"₦{tg['cost_avoided_ngn'] / 1e9:,.2f}B", "recycling", small=True,
            note=f"{tg['paper_avoided_tonnes']:,.0f} t of paper", foot=[ASSUMED]),
        kpi("Cost per learner per cycle", f"₦{tg['cost_per_learner_per_cycle_ngn']:,.0f}" if tg[
            "cost_per_learner_per_cycle_ngn"] else "–", "payments", small=True,
            note=f"₦{tg['cost_ngn'] / 1e9:,.2f}B spent", foot=[ASSUMED]),
    ], cols=4)

    # ---- 2 · Where to target ---------------------------------------------------------------------------
    with st.container(border=True):
        st.html('<p class="k-sec-title">Where to target</p><p class="k-sec-sub">Targeting score by state (0–100). '
                f'The top {r.top_n} states receive the rollout.</p>')
        mc, lc = st.columns([1.15, 1], gap="medium")
        hover = t.assign(drop=t["completion_drop_pp"].round(0).astype(int).astype(str) + " pts",
                         gpi=t["pry_gpi"].round(2).astype(str), tgt=t["learners_targeted"].map(num),
                         cls=t["classes_targeted"].map(num))
        with mc:
            st.plotly_chart(choropleth(hover, "score", "state", "Targeting score", fmt=".0f", height=380,
                                       hover_cols={"drop": "Completion drop", "gpi": "Girls/boy primary",
                                                   "tgt": "Textbook learners", "cls": "Curriculum classes"}),
                            width="stretch", config={"displayModeBar": False})
        with lc:
            top = t.head(10).reset_index(drop=True)
            st.dataframe(top[["unit_name", "score", "pry_gpi", "classes_targeted", "learners_targeted"]].rename(columns={
                "unit_name": "State", "score": "Score", "pry_gpi": "Girls/boy", "classes_targeted": "Classes",
                "learners_targeted": "Learners"}),
                hide_index=True, width="stretch", height=380,
                column_config={"State": st.column_config.TextColumn(width="small"),
                               "Score": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f",
                                                                        width="small"),
                               "Girls/boy": st.column_config.NumberColumn(format="%.2f", width="small"),
                               "Classes": st.column_config.NumberColumn(format="%,d", width="small",
                                                                        help="Curriculum classes equipped"),
                               "Learners": st.column_config.NumberColumn(format="%,d",
                                                                         help="Learners given reusable textbooks")})

    # ---- 3 · Why this place? + Targeted vs even --------------------------------------------------------
    w1, w2 = st.columns(2, gap="medium")
    with w1:
        with st.container(border=True):
            st.html('<p class="k-sec-title">Why this place?</p><p class="k-sec-sub">Points each component adds to '
                    'the score.</p>')
            pick = st.selectbox("State", list(t["unit_name"]), index=0, key="su_pick", label_visibility="collapsed")
            row = t[t["unit_name"] == pick].iloc[0]
            segs = "".join(
                f'<div style="width:{row[f"pts_{k}"]:.1f}%;background:{c}" title="{SUSTAIN[k][0]}">'
                f'+{row[f"pts_{k}"]:.0f}</div>'
                for k, c in PART_COLOURS.items() if row[f"pts_{k}"] > 0.5)
            legend = "".join(f'<span><i style="background:{c}"></i>{SUSTAIN[k][0].split(" (")[0]}</span>'
                             for k, c in PART_COLOURS.items() if row[f"pts_{k}"] > 0.5)
            st.html(f"""<div style="display:flex;justify-content:space-between;align-items:baseline;margin:2px 0 8px 0">
<span class="k-eyebrow">{icon('track_changes')} {pick}</span>
<span class="k-mono" style="font-size:26px;font-weight:600">{row['score']:.0f}<span style="font-size:14px;color:var(--k-faint)"> / 100</span></span></div>
<div class="k-stack">{segs}</div>
<div class="k-legend">{legend}</div>
<div style="margin-top:8px">
<div class="k-drv"><div class="h"><b>Dropout risk</b><span>+{row['pts_dropout']:.0f}</span></div>
<div class="d">Completion falls {row['completion_drop_pp']:.0f} pts primary→JSS · {row['jss_oos_rate_pct']:.0f}% of 12–14s out of school · girls per boy {row['pry_gpi']:.2f}</div></div>
<div class="k-drv"><div class="h"><b>Resource pressure</b><span>+{row['pts_pressure']:.0f}</span></div>
<div class="d">{row['ltr']:.0f} learners per teacher · {row['lcr']:.0f} per classroom · {row['textbook_gap']:.0%} of JSS learners without a Basic Science textbook</div></div>
<div class="k-drv"><div class="h"><b>Learner volume</b><span>+{row['pts_volume']:.0f}</span></div>
<div class="d">{num(row['basic_enrol'])} public primary and JSS learners; each reusable set serves several cohorts</div></div>
</div>""")
    with w2:
        with st.container(border=True):
            gain = m["targeting_gain"] or 0
            st.html(f"""<p class="k-sec-title">Targeted rollout vs spread evenly</p>
<p class="k-sec-sub">Same budget: top {r.top_n} states vs an equal split across all 37.</p>
<div class="k-mono" style="font-size:44px;font-weight:600;color:var(--k-gold);margin:6px 0 0 0">{'+' if gain >= 0 else ''}{gain:.0%}</div>
<div class="k-note" style="color:var(--k-muted);margin-bottom:12px">score-weighted reach from targeting</div>
<div class="k-row"><span>Learners, targeted</span><span>{compact(tg['learners_reached'])} · {tg['states_reached']} states</span></div>
<div class="k-row"><span>Learners, even split</span><span>{compact(ev['learners_reached'])} · {ev['states_reached']} states</span></div>
<div class="k-row"><span>Score-weighted reach, targeted</span><span>{compact(tg['score_weighted_reach'])}</span></div>
<div class="k-row"><span>Score-weighted reach, even</span><span>{compact(ev['score_weighted_reach'])}</span></div>
<p class="k-note" style="color:var(--k-muted);margin-top:12px">Both reach the same number of learners and avoid the
same paper; targeting puts them where dropout risk, pressure and volume are highest.</p>""")

    # ---- 4 · Full ranking ------------------------------------------------------------------------------
    with st.container(border=True):
        st.html('<p class="k-sec-title">Full ranking and components</p><p class="k-sec-sub">Each component is the '
                'average percentile of its inputs across the 37 states.</p>')
        show = t.rename(columns={"unit_name": "State", "score": "Score", "c_dropout": "Dropout risk",
                                 "c_pressure": "Resource pressure", "c_volume": "Learner volume",
                                 "c_flood": "Flood exposure", "pry_gpi": "Girls/boy primary",
                                 "jss_gpi": "Girls/boy JSS", "classes_targeted": "Curriculum classes",
                                 "learners_targeted": "Learners (targeted)",
                                 "learners_even": "Learners (even)"})
        st.dataframe(show[["State", "Score", "Dropout risk", "Resource pressure", "Learner volume", "Flood exposure",
                           "Girls/boy primary", "Girls/boy JSS", "Curriculum classes", "Learners (targeted)",
                           "Learners (even)"]],
                     hide_index=True, width="stretch", height=360,
                     column_config={c: st.column_config.ProgressColumn(c, min_value=0.0, max_value=1.0, format="%.2f")
                                    for c in ["Dropout risk", "Resource pressure", "Learner volume", "Flood exposure"]}
                     | {"Score": st.column_config.NumberColumn(format="%.0f"),
                        "Girls/boy primary": st.column_config.NumberColumn(format="%.2f"),
                        "Girls/boy JSS": st.column_config.NumberColumn(format="%.2f"),
                        "Curriculum classes": st.column_config.NumberColumn(format="%,d"),
                        "Learners (targeted)": st.column_config.NumberColumn(format="%,d"),
                        "Learners (even)": st.column_config.NumberColumn(format="%,d")})
        st.download_button("Download ranking (CSV)", show.to_csv(index=False).encode(), "klasora_sustainability.csv",
                           "text/csv", icon=":material/download:")
        st.caption("Learners reached = budget ÷ (books per learner × cost per book). Targeted states share them in "
                   "proportion to score × enrolment, capped at half their enrolment. Textbooks not printed = learners "
                   "× books per learner × (reuse cycles − 1). Curriculum classes = curriculum budget ÷ (kit cost + "
                   "training per teacher), shared by the same rule; learner-years = classes × learners per kit × "
                   "years in use.")
        st.html(f'{source_chip("MICS 2021")} {source_chip("UBEC Digest 2022")} '
                f'{source_chip("NIHSA 2026 (optional)")}')
    # room at the end so the sticky filter rail never has to slide up when the page bottoms out
    st.html('<div style="height:140px"></div>')
