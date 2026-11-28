"""Choropleth maps in the design system's colour-blind-safe sequential scale (teal = well served, coral = critical)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

from components.ui import AMOUNT, SCALE, SCALE_REVERSED, theme_type, tokens
from klasora.config import PROCESSED_DIR

GEO = {"state": (PROCESSED_DIR / "geo" / "states.geojson", "properties.shapeISO"),
       "lga": (PROCESSED_DIR / "geo" / "lgas.geojson", "properties.adm2_pcode"),
       "jss": (PROCESSED_DIR / "geo" / "states.geojson", "properties.shapeISO")}
SCHOOLS = PROCESSED_DIR / "geo" / "public_primary_schools.csv"


def _geojson(level: str) -> dict:
    p = GEO[level][0]
    return _read_geojson(str(p), p.stat().st_mtime_ns)


@lru_cache(maxsize=4)
def _read_geojson(path: str, mtime_ns: int) -> dict:
    return json.loads(Path(path).read_text())


def choropleth(df: pd.DataFrame, value: str, level: str, label: str, fmt: str = ",.0f",
               higher_is_worse: bool = True, height: int = 520, hover_cols: dict | None = None,
               points: pd.DataFrame | None = None, amount: bool = False,
               bands: list[tuple[float, str]] | None = None,
               zmin: float | None = None, zmax: float | None = None) -> go.Figure:
    """`hover_cols` maps extra column -> tooltip label. The view fits to the units in `df`."""
    t = tokens()
    hover_cols = hover_cols or {}
    custom = df[["unit_name", *hover_cols]].astype(str).to_numpy()
    hover = "<b>%{customdata[0]}</b><br>" + f"{label}: %{{z:{fmt}}}"
    for i, lab in enumerate(hover_cols.values(), start=1):
        hover += f"<br>{lab}: %{{customdata[{i}]}}"
    colorbar = dict(title=None, thickness=10, len=0.6, tickformat=fmt, outlinewidth=0,
                    tickfont=dict(color=t["muted"], family="JetBrains Mono", size=11))
    if bands:  # words instead of numbers on the legend, e.g. Low / Moderate / High / Critical pressure
        colorbar.update(tickvals=[v for v, _ in bands], ticktext=[lab for _, lab in bands],
                        tickfont=dict(color=t["ink"], family="Inter", size=12))
    fig = go.Figure(go.Choropleth(
        geojson=_geojson(level), featureidkey=GEO[level][1], z=df[value],
        locations=df["unit_id"].str.replace("-JSS", "", regex=False),
        zmin=zmin, zmax=zmax, customdata=custom, hovertemplate=hover + "<extra></extra>",
        colorscale=[[i / 4, c] for i, c in enumerate(
            AMOUNT[theme_type()] if amount else (SCALE if higher_is_worse else SCALE_REVERSED))],
        marker_line_color=t["bg"], marker_line_width=0.25 if level == "lga" else 0.8,
        colorbar=colorbar,
    ))
    if points is not None and len(points):
        fig.add_trace(go.Scattergeo(lon=points["lon"], lat=points["lat"], mode="markers", hoverinfo="skip",
                                    marker=dict(size=2.5, color=t["ink"], opacity=0.35), name="Public primary school"))
    fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)",  # fits to the rows passed in
                    projection_type="mercator")
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      showlegend=False, hoverlabel=dict(font_family="Inter", bgcolor=t["s2"], font_color=t["ink"],
                                                        bordercolor=t["line"]))
    return fig


def schools_in_state(state_name: str) -> pd.DataFrame | None:
    if not SCHOOLS.exists():
        return None
    s = pd.read_csv(SCHOOLS)
    return s[s["state"] == state_name]
