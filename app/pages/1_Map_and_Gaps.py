import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/ (for `components`)

import json

import plotly.express as px
import streamlit as st
from components.common import page

from klasora.config import PARAMS, PROCESSED_DIR
from klasora.data import load_units
from klasora.model.gaps import compute_gaps

# Single-hue sequential ramp (light = low, dark = high), from the dataviz reference palette.
SEQ_BLUE = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
GEO = {"state": (PROCESSED_DIR / "geo" / "states.geojson", "properties.shapeISO"),
       "lga": (PROCESSED_DIR / "geo" / "lgas.geojson", "properties.adm2_pcode")}

METRICS = {
    "oos": ("Out-of-school children (primary age)", ",.0f", "oos"),
    "oos_rate": ("Out-of-school rate", ".0%", "oos"),
    "ltr": ("Learners per teacher", ".1f", "teachers"),
    "lcr": ("Learners per classroom", ".1f", "classrooms"),
    "overcrowding_teacher_gap": ("Teachers short of target ratio", ",.0f", "teachers"),
    "teacher_surplus": ("Surplus teachers", ",.0f", "teachers"),
}

level = page("Map & Gaps", "🗺️")
st.header("Where are the gaps?")

metric = st.radio("Show", list(METRICS), format_func=lambda k: METRICS[k][0], horizontal=True)
label, fmt, src_field = METRICS[metric]
df = compute_gaps(load_units(level), PARAMS)
df["source_note"] = df[f"{src_field}_source"].astype(str) + " (" + df[f"{src_field}_vintage"].astype(str) + ")"
df["modelled"] = df["is_modelled"].map({True: "modelled", False: "published"})

map_col, bar_col = st.columns([3, 2])

with map_col:
    geo_path, key = GEO.get(level, (None, None))
    if geo_path and geo_path.exists():
        geojson = json.loads(geo_path.read_text())
        fig = px.choropleth(
            df, geojson=geojson, locations="unit_id", featureidkey=key, color=metric,
            color_continuous_scale=SEQ_BLUE, hover_name="unit_name",
            hover_data={"unit_id": False, metric: f":{fmt}", "source_note": True, "modelled": True},
            labels={metric: label, "source_note": "Source", "modelled": "Data"},
        )
        fig.update_geos(fitbounds="locations", visible=False)
        fig.update_traces(marker_line_color="#FFFDF8", marker_line_width=1 if level == "state" else 0.2)
        fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=520, paper_bgcolor="rgba(0,0,0,0)",
                          coloraxis_colorbar=dict(title=None, thickness=10, tickformat=fmt))
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("Map boundaries are not available for this data level; see the ranking and table.")

with bar_col:
    st.markdown(f"**Top 10: {label}**")
    top = df.sort_values(metric, ascending=False).head(10).iloc[::-1]
    bar = px.bar(top, x=metric, y="unit_name", orientation="h", hover_name="unit_name",
                 hover_data={"unit_name": False, metric: f":{fmt}", "source_note": True},
                 labels={metric: label, "unit_name": "", "source_note": "Source"})
    bar.update_traces(marker_color=SEQ_BLUE[4], marker_cornerradius=4, width=0.6)
    bar.update_layout(margin=dict(l=0, r=10, t=0, b=0), height=480, paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", xaxis=dict(tickformat=fmt, gridcolor="#E6E0D4", title=None))
    st.plotly_chart(bar, width="stretch")

with st.expander("Table view (all units)"):
    cols = ["unit_name", "zone", "learners", "teachers", "classrooms", "oos", "primary_age_pop", "ltr", "lcr",
            "overcrowding_teacher_gap", "teacher_surplus", "modelled"]
    st.dataframe(df[cols].sort_values(metric if metric in cols else "oos", ascending=False), hide_index=True,
                 width="stretch",
                 column_config={"ltr": st.column_config.NumberColumn("Learners/teacher", format="%.1f"),
                                "lcr": st.column_config.NumberColumn("Learners/classroom", format="%.1f")})

st.caption(f"Target ratios: {PARAMS['target_ltr'].value:.0f} learners per teacher, "
           f"{PARAMS['target_lcr'].value:.0f} per classroom (see Methodology for their status).")
