import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.maps import choropleth  # noqa: E402
from components.ui import (assumption_chip, card, grid, kpi, num, page_header, source_chip,  # noqa: E402
                           vintage_chip)

from klasora.config import PARAMS  # noqa: E402
from klasora.sustainability import COMPONENTS, SustainInput, allocate  # noqa: E402

page_header("Sustainability Learning", [vintage_chip("2021–2026"), assumption_chip("Assumed kit cost")],
            "Where should sustainability curricula and reusable learning materials go first? Klasora ranks states by "
            "flood exposure, learning gaps and missing materials, then allocates a budget for reusable class kits.")

left, right = st.columns([1, 2.2], gap="large")
with left:
    with st.container(border=True):
        st.markdown("#### What matters most?")
        w_c = st.slider("Flood exposure", 0.0, 2.0, 1.0, 0.25, key="su_wc",
                        help=COMPONENTS["climate"][2])
        w_l = st.slider("Learning gap", 0.0, 2.0, 1.0, 0.25, key="su_wl", help=COMPONENTS["learning"][2])
        w_m = st.slider("Materials gap", 0.0, 2.0, 1.0, 0.25, key="su_wm", help=COMPONENTS["materials"][2])
        st.markdown("#### Budget")
        budget = st.slider("Kit budget", 0.5, 20.0, 2.0, 0.5, key="su_budget", format="₦%.1fB")
        cover = st.slider("Max share of a state's JSS classes", 0.1, 1.0, 0.5, 0.1, key="su_cover",
                          help="A ceiling so kits spread across more states instead of saturating one.")
        with st.expander("Kit assumptions"):
            kc = st.number_input("Cost per kit (₦ million)", 0.05, 2.0, PARAMS["kit_cost"].value, 0.01)
            kl = st.number_input("Learners per kit (one class)", 20, 60, int(PARAMS["kit_learners"].value))
            ky = st.number_input("Years each kit is reused", 1, 8, int(PARAMS["kit_reuse_years"].value))
            st.caption("A kit = one class set of reusable climate/resource-use readers plus a teacher guide, taught "
                       "through Basic Science & Technology and Social Studies.")

ov = tuple((k, v) for k, v in {"kit_cost": kc, "kit_learners": kl, "kit_reuse_years": ky}.items()
           if v != PARAMS[k].value)
try:
    t, m = allocate(SustainInput(budget * 1_000, w_c, w_l, w_m, cover, ov))
except ValueError as e:
    right.error(str(e))
    st.stop()

with right:
    st.markdown("#### Sustainability-learning priority by state")
    d = t.assign(flood=(t["flood_high_risk_lga_share"] * 100).round().astype(int).astype(str) + "% of LGAs",
                 read=t["reading_total_pct"].astype(int).astype(str) + "% read",
                 kits_s=t["kits"].map(num))
    st.plotly_chart(choropleth(d, "priority", "state", "Priority (0–1)", fmt=".2f", height=420,
                               hover_cols={"flood": "High flood risk", "read": "Foundational reading",
                                           "kits_s": "Kits allocated"}),
                    width="stretch", config={"displayModeBar": False})
    uplift = m["priority_weighted_reach"] / m["priority_weighted_reach_proportional"] - 1 \
        if m["priority_weighted_reach_proportional"] else None
    grid([
        kpi("JSS learners reached each year", num(m["learners_reached_per_year"]), "school", glow=True,
            note=f"{num(m['kits'])} reusable kits in {m['states_reached']} states · "
                 f"{num(m['learner_years_over_kit_life'])} learner-years over the kits' life"),
        kpi("Single-use books avoided", num(m["single_use_books_avoided"]), "recycling", small=True,
            note="Each later cohort reuses the class set instead of new copies (SDG 12)."),
        kpi("Cost per learner-year", f"₦{m['cost_per_learner_year'] * 1e6:,.0f}" if m["cost_per_learner_year"] else "–",
            "payments", small=True, note=f"Total ₦{m['cost_total'] / 1000:,.2f}B"),
        kpi("Targeting gain", f"+{uplift:.0%}" if uplift is not None else "–", "my_location", small=True,
            note="Priority-weighted reach vs spreading the same kits by enrolment."),
    ], cols=2)

st.markdown("#### Ranking and allocation")
show = t.rename(columns={"unit_name": "State", "c_climate": "Flood exposure", "c_learning": "Learning gap",
                         "c_materials": "Materials gap", "priority": "Priority", "kits": "Kits",
                         "learners_reached": "Learners reached", "high_risk_lgas_n": "High-risk LGAs",
                         "reading_total_pct": "Reading %"})
bar = {c: st.column_config.ProgressColumn(c, min_value=0.0, max_value=1.0, format="%.2f")
       for c in ["Flood exposure", "Learning gap", "Materials gap", "Priority"]}
st.dataframe(show[["State", "Priority", "Flood exposure", "Learning gap", "Materials gap", "High-risk LGAs",
                   "Reading %", "Kits", "Learners reached"]],
             hide_index=True, width="stretch", height=420, column_config=bar)
st.download_button("Download ranking (CSV)", show.to_csv(index=False).encode(), "klasora_sustainability.csv",
                   "text/csv", icon=":material/download:")

card(f"""<div class="k-eyebrow">How to read this</div>
<p style="margin:8px 0 6px 0">Each component is a published state figure scaled 0–1. <b>Flood exposure</b> is the share of
the state's LGAs at high flood risk; <b>learning gap</b> is the share of children aged 7–14 without foundational
reading; <b>materials gap</b> is the share of JSS learners without a Basic Science &amp; Technology textbook. Priority is
their weighted average. Kits go to the highest-priority states first, up to the coverage ceiling.</p>
<p style="margin:0;color:var(--k-muted)">{source_chip("NIHSA Flood Outlook 2026")} {source_chip("MICS 2021")}
{source_chip("UBEC Digest 2022")} Kit cost, class size and reuse years are labelled assumptions.</p>""")
