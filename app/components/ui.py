"""Klasora UI kit: "Dawn Civic-Tech" design system rendered in Streamlit.

Tokens come from design/stitch/klasora_design_system.md. Custom HTML is used only for
presentation (KPI tiles, chips, cards); every number passed in comes from the klasora package.
"""

from __future__ import annotations

import html
from pathlib import Path

import streamlit as st

STATIC = Path(__file__).resolve().parents[1] / "static"

# Colour-blind-safe sequential scale from the design: well served -> critical
SCALE = ["#0D9488", "#4CBCAF", "#E8C589", "#F5B544", "#E05252"]
SCALE_REVERSED = list(reversed(SCALE))
# Single-hue amount scale (how much is allocated): faint -> dawn gold
AMOUNT = {"dark": ["#1D2A45", "#5E4200", "#BF8612", "#F5B544", "#FCBB49"],
          "light": ["#EFEAE0", "#FFDEA7", "#FFBE4C", "#BF8612", "#7F5700"]}

TOKENS = {
    "dark": dict(bg="#0B1220", s1="#111B2E", s2="#162138", s3="#1D2A45", line="#303D57", ink="#D9E2FD",
                 muted="#C7C4D7", faint="#918FA0", gold="#F5B544", gold2="#FCBB49", indigo="#4338CA",
                 primary="#C3C0FF", teal="#6BD8CB", coral="#FFB3AF", amber_bg="rgba(245,181,68,.14)",
                 amber_ink="#FCBB49", glow="0 0 24px rgba(245,181,68,.14)"),
    "light": dict(bg="#FAF7F2", s1="#F5F1EA", s2="#EFEAE0", s3="#E8E2D5", line="#C7C4D7", ink="#111B2E",
                  muted="#464554", faint="#777586", gold="#7F5700", gold2="#BF8612", indigo="#4338CA",
                  primary="#2A14B4", teal="#00423C", coral="#AF2E32", amber_bg="#FFDEA7",
                  amber_ink="#5E4200", glow="0 0 0 rgba(0,0,0,0)"),
}


def theme_type() -> str:
    try:
        t = st.context.theme.type
        return t if t in TOKENS else "dark"
    except Exception:
        return "dark"


def tokens() -> dict:
    return TOKENS[theme_type()]


def inject_css() -> None:
    t = tokens()
    st.html(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700&family=Plus+Jakarta+Sans:wght@600;700&display=swap');
:root {{ --k-bg:{t['bg']}; --k-s1:{t['s1']}; --k-s2:{t['s2']}; --k-s3:{t['s3']}; --k-line:{t['line']};
        --k-ink:{t['ink']}; --k-muted:{t['muted']}; --k-faint:{t['faint']}; --k-gold:{t['gold']};
        --k-gold2:{t['gold2']}; --k-indigo:{t['indigo']}; --k-primary:{t['primary']}; --k-teal:{t['teal']};
        --k-coral:{t['coral']}; --k-amber-bg:{t['amber_bg']}; --k-amber-ink:{t['amber_ink']}; }}
.block-container {{ padding-top: 4.4rem; max-width: 1440px; }}
.k-ms {{ font-family: 'Material Symbols Rounded'; font-weight: 300; font-size: 20px; line-height: 1;
         vertical-align: -4px; font-variation-settings: 'wght' 300; }}
.k-mono {{ font-family: 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; }}
.k-head {{ display:flex; align-items:center; gap:14px; flex-wrap:wrap; margin: 0 0 6px 0; }}
.k-head h1 {{ font-family:'Plus Jakarta Sans',sans-serif; font-size: 34px; line-height: 40px; font-weight:700;
              letter-spacing:-.5px; margin:0; padding:0; color: var(--k-ink); }}
.k-sub {{ color: var(--k-muted); font-size: 16px; margin: 0 0 18px 0; max-width: 980px; }}
.k-chip {{ display:inline-flex; align-items:center; gap:6px; border-radius:9999px; padding: 4px 11px;
           font-size: 13px; font-weight:500; letter-spacing:.2px; border:1px solid var(--k-line);
           color: var(--k-muted); background: var(--k-s1); max-width: 100%; white-space: normal;
           line-height: 18px; }}
.k-head .k-chip {{ white-space: nowrap; }}
.k-foot .k-chip {{ display: inline-block; overflow-wrap: anywhere; }}
.k-chip .k-ms {{ font-size: 16px; vertical-align: -3px; }}
.k-chip.syn {{ background: var(--k-amber-bg); color: var(--k-amber-ink); border-color: transparent; }}
.k-chip.ok {{ color: var(--k-teal); }}
.k-chip.gold {{ color: var(--k-gold); border-color: var(--k-gold); }}
.k-grid {{ display:grid; gap: 16px; margin: 4px 0 18px 0; }}
.k-card {{ background: var(--k-s1); border:1px solid var(--k-line); border-radius: 16px; padding: 18px 20px; }}
.k-card.glow {{ box-shadow: {t['glow']}; border-color: var(--k-gold); }}
.k-kpi h4 {{ font-family:Inter,sans-serif; font-size: 13px; font-weight:500; letter-spacing:.25px; color: var(--k-muted);
             margin:0 0 10px 0; padding:0; display:flex; justify-content:space-between; align-items:center; }}
.k-kpi .k-val {{ font-family:'JetBrains Mono',monospace; font-variant-numeric: tabular-nums; font-size: 40px;
                 line-height: 46px; font-weight: 600; letter-spacing:-.75px; color: var(--k-ink); }}
.k-kpi .k-val.sm {{ font-size: clamp(20px, 2vw, 30px); line-height: 1.2; }}
.k-kpi {{ min-width: 0; }}
.k-kpi .k-note {{ color: var(--k-muted); font-size: 13.5px; margin-top: 6px; min-height: 18px; }}
.k-kpi .k-foot {{ margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--k-line); display:flex; gap:6px; flex-wrap:wrap; }}
.k-delta-up {{ color: var(--k-teal); }} .k-delta-down {{ color: var(--k-coral); }}
.k-eyebrow {{ font-size: 12.5px; font-weight:600; letter-spacing: 1px; text-transform: uppercase; color: var(--k-gold); }}
.k-insight h3 {{ font-family:'Plus Jakarta Sans',sans-serif; font-size: 22px; line-height: 29px; margin: 8px 0 10px 0; color: var(--k-ink); }}
.k-rank {{ display:grid; grid-template-columns: 40px 1fr auto; gap: 4px 14px; align-items:center; padding: 12px 0;
           border-bottom: 1px solid var(--k-line); }}
.k-rank:last-child {{ border-bottom: none; }}
.k-rank .n {{ font-family:'JetBrains Mono',monospace; color: var(--k-faint); font-size: 15px; }}
.k-rank .name {{ font-weight:600; font-size: 16px; color: var(--k-ink); }}
.k-rank .meta {{ grid-column: 2 / 4; color: var(--k-muted); font-size: 13.5px; }}
.k-rank .ratio {{ font-family:'JetBrains Mono',monospace; font-size: 18px; font-weight:600; }}
.k-step {{ display:flex; gap:14px; padding: 12px 0; border-bottom:1px solid var(--k-line); }}
.k-step:last-child {{ border-bottom:none; }}
.k-step .n {{ font-family:'JetBrains Mono',monospace; color: var(--k-gold); font-size: 15px; min-width: 26px; }}
.k-step .verb {{ font-size:12.5px; text-transform:uppercase; letter-spacing:1px; color: var(--k-faint); }}
.k-step .big {{ font-family:'JetBrains Mono',monospace; font-size: 22px; font-weight:600; color: var(--k-ink); }}
.k-trace {{ font-family:'JetBrains Mono',monospace; font-size: 13px; color: var(--k-muted); line-height: 20px; }}
.k-trace b {{ color: var(--k-gold); font-weight: 600; }}
.k-brand-tag {{ color: var(--k-faint); font-size: 13px; margin: 2px 0 0 2px; }}
div[data-testid="stSidebarNav"] a span {{ font-size: 15px; }}
/* ---- tablets: Streamlit only stacks columns below 640px, so let squeezed columns wrap ---- */
@media (min-width: 641px) and (max-width: 1100px) {{
  div[data-testid="stHorizontalBlock"]:has(> div[data-testid="stColumn"]) {{ flex-wrap: wrap; }}
  div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {{ min-width: min(280px, 100%); flex-grow: 1; }}
}}
/* ---- tablets and phones ---- */
@media (max-width: 900px) {{
  .k-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 12px; }}
  .k-kpi .k-val {{ font-size: 32px; line-height: 38px; }}
}}
@media (max-width: 640px) {{
  .block-container {{ padding-top: 3.6rem; padding-left: 1rem; padding-right: 1rem; }}
  .k-head h1 {{ font-size: 26px; line-height: 32px; }}
  .k-head {{ gap: 8px; }}
  .k-head .k-chip {{ white-space: normal; }}
  .k-sub {{ font-size: 15px; }}
  .k-card {{ padding: 14px 16px; border-radius: 14px; }}
  .k-kpi .k-val {{ font-size: 28px; line-height: 34px; }}
  .k-kpi .k-val.sm {{ font-size: 24px; line-height: 30px; }}
  .k-insight h3 {{ font-size: 19px; line-height: 25px; }}
  .k-step .big {{ font-size: 19px; }}
  /* segmented controls / pills wrap instead of running off-screen */
  div[data-testid="stButtonGroup"] > div {{ flex-wrap: wrap !important; }}
  /* Streamlit columns stack on phones: give stacked columns breathing room */
  div[data-testid="stHorizontalBlock"] {{ gap: 0.75rem; }}
}}
@media (max-width: 480px) {{
  .k-grid {{ grid-template-columns: minmax(0, 1fr) !important; }}
}}
</style>""")


def icon(name: str) -> str:
    return f'<span class="k-ms" aria-hidden="true">{html.escape(name)}</span>'


def chip(text: str, kind: str = "", icon_name: str | None = None, title: str | None = None) -> str:
    """A small tag. `title` adds hover text (shown as a native tooltip; also read by screen readers)."""
    ic = icon(icon_name) if icon_name else ""
    tip = f' title="{html.escape(title)}" style="cursor:help"' if title else ""
    return f'<span class="k-chip {kind}"{tip}>{ic}{html.escape(text)}</span>'


def source_chip(text: str) -> str:
    return chip(f"Source: {text}", icon_name="database")


def vintage_chip(text: str) -> str:
    return chip(f"Data vintage: {text}", icon_name="calendar_month")


def modelled_chip(text: str = "Modelled data") -> str:
    return chip(text, "syn", "science")


def assumption_chip(text: str = "Assumed unit costs", title: str | None = None) -> str:
    return chip(text, "syn", "tune", title)


def verified_chip(text: str = "Verified optimiser") -> str:
    return chip(text, "ok", "verified")


QUALITY = {
    "reported": ("Reported", "ok", "check_circle"),
    "carried_forward": ("Carried forward", "syn", "history"),
    "sparse": ("Sparse", "syn", "grain"),
    "missing": ("No data in source", "", "block"),
    "proxy": ("Proxy", "syn", "alt_route"),
    "modelled": ("Modelled", "syn", "science"),
    "external": ("External source", "", "open_in_new"),
}


def quality_chip(q: str, year: int | None = None) -> str:
    label, kind, ic = QUALITY.get(q, (q, "", "info"))
    if q == "sparse" and year:
        label = f"Sparse · latest {year}"
    return chip(label, kind, ic)


def page_header(title: str, chips: list[str] | None = None, subtitle: str | None = None) -> None:
    chips_html = " ".join(chips or [])
    sub = f'<p class="k-sub">{html.escape(subtitle)}</p>' if subtitle else ""
    st.html(f'<div class="k-head"><h1>{html.escape(title)}</h1>{chips_html}</div>{sub}')


def kpi(label: str, value: str, icon_name: str = "", note: str = "", foot: list[str] | None = None,
        small: bool = False, glow: bool = False) -> str:
    ic = icon(icon_name) if icon_name else ""
    foot_html = f'<div class="k-foot">{"".join(foot)}</div>' if foot else ""
    note_html = f'<div class="k-note">{note}</div>' if note else ""
    return (f'<div class="k-card k-kpi{" glow" if glow else ""}"><h4><span>{html.escape(label)}</span>{ic}</h4>'
            f'<div class="k-val{" sm" if small else ""}">{html.escape(value)}</div>{note_html}{foot_html}</div>')


def grid(items: list[str], cols: int = 4) -> None:
    st.html(f'<div class="k-grid" style="grid-template-columns: repeat({cols}, minmax(0, 1fr));">{"".join(items)}</div>')


def card(inner_html: str, glow: bool = False, extra_class: str = "") -> None:
    st.html(f'<div class="k-card {extra_class}{" glow" if glow else ""}">{inner_html}</div>')


def meter(key: str, segments: list[tuple[float, str]]) -> str:
    """A horizontal meter. `segments` are (share of the whole, 0-1, CSS class 'a' or 'b'). `key` lets the motion layer
    slide the segments from their previous widths when the values change."""
    spans = "".join(f'<span class="{cls}" style="width:{max(0.0, min(1.0, share)) * 100:.2f}%"></span>'
                    for share, cls in segments)
    return f'<div class="k-meter" data-k-key="{html.escape(key)}" role="presentation">{spans}</div>'


def ratio(x: float | None) -> str:
    return "–" if x is None or x != x else f"{x:.1f}:1"


def num(x: float | None) -> str:
    return "–" if x is None or x != x else f"{x:,.0f}"


def compact(x: float | None) -> str:
    if x is None or x != x:
        return "–"
    if abs(x) >= 1e6:
        return f"{x / 1e6:.2f}M"
    if abs(x) >= 1e4:
        return f"{x / 1e3:,.0f}k"
    return f"{x:,.0f}"


def money_m(x_million: float | None, sym: str = "₦") -> str:
    """Model costs are in millions of the country's currency (NGN for Nigeria, TZS for Tanzania)."""
    if x_million is None or x_million != x_million:
        return "–"
    sp = " " if len(sym) > 1 else ""
    if abs(x_million) >= 1_000:
        return f"{sym}{sp}{x_million / 1_000:,.1f}B"
    if abs(x_million) >= 1:
        return f"{sym}{sp}{x_million:,.1f}M"
    return f"{sym}{sp}{x_million * 1_000:,.0f}k"


def naira_m(x_million: float | None) -> str:
    """Costs in the model are NGN million."""
    return money_m(x_million, "₦")
