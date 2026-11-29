"""Landing-page motion: CSS entrance and hover transitions plus one small, dependency-free script.

Design rules (restrained, institutional): 300-700 ms, small distances, ease-out curves, no bounce, no looping motion.
Everything sits behind `prefers-reduced-motion: no-preference`; with reduced motion, or if the script never runs,
the page renders exactly as it does without this module (content is only hidden once the script has started).

The script is one IntersectionObserver (no scroll listeners) that:
  * reveals `.l-section` blocks and `st-key-l_rv_*` containers as they enter the viewport, with a per-card stagger;
  * counts up `.l-count` figures and then restores the server-rendered text exactly, so no figure is altered;
  * sweeps the Nigeria map's states in north to south and outlines the hovered state.
"""

from __future__ import annotations

import streamlit as st

CSS = """<style>
:root { --k-ease: cubic-bezier(.22,.61,.36,1); --k-ease-out: cubic-bezier(.16,1,.3,1); }

/* ---- hero photo on its own layer so it can fade, settle, drift and zoom without moving the text ---- */
.st-key-l_hero { isolation: isolate; overflow: hidden; }
.st-key-l_hero::before, .st-key-l_hero::after { content: ""; position: absolute; pointer-events: none; }
.st-key-l_hero::before { inset: -10% 0 -4% 0; z-index: -2;
  background: url("app/static/hero-classroom.jpg") center / cover no-repeat;
  transition: scale 1.8s var(--k-ease-out); }
.st-key-l_hero::after { inset: 0; z-index: -1;
  background: linear-gradient(to bottom, rgba(11,18,32,.38), rgba(11,18,32,.55) 50%, rgba(11,18,32,.88)),
              radial-gradient(120% 80% at 50% 110%, rgba(11,18,32,.55), rgba(11,18,32,0) 60%); }

/* ---- navigation and focus (always on: these are not motion) ---- */
.l-links a { position: relative; padding: 2px 0; transition: color .25s var(--k-ease); }
.l-links a::after { content: ""; position: absolute; left: 0; right: 0; bottom: -3px; height: 1.5px;
  background: var(--k-gold); transform: scaleX(0); transform-origin: left; transition: transform .3s var(--k-ease); }
.l-links a:hover::after, .l-links a:focus-visible::after { transform: scaleX(1); }
.l-links a:focus-visible, .l-brand:focus-visible, .l-foot a:focus-visible {
  outline: 2px solid var(--k-gold); outline-offset: 4px; border-radius: 4px; color: var(--k-ink); }
.l-foot a { transition: color .25s var(--k-ease); }
.l-foot a:hover { color: var(--k-gold); }
[data-testid="stMain"] button:focus-visible, [data-testid="stMain"] a[data-testid^="stBaseLinkButton"]:focus-visible {
  outline: 2px solid var(--k-gold) !important; outline-offset: 2px; }

/* ---- cards: hover lift, border and background warm slightly ---- */
.l-card, .l-stat, .l-fig { transition: border-color .35s var(--k-ease), background-color .35s var(--k-ease),
  box-shadow .35s var(--k-ease), transform .35s var(--k-ease); }
.l-card:hover, .l-stat:hover { border-color: rgba(245,181,68,.42); background-color: var(--k-s2);
  box-shadow: 0 10px 28px rgba(0,0,0,.22), 0 0 0 1px rgba(245,181,68,.06); }
.l-card > .k-ms { display: inline-block; transition: transform .35s var(--k-ease), color .35s var(--k-ease); }
.l-card:hover > .k-ms { color: var(--k-gold); }
.l-num { font-variant-numeric: tabular-nums; }

/* sequence bar on the step cards (3-step tour, how it works, method): drawn in order as the row appears */
#start .l-card, #how-it-works .l-card, #methodology .l-card { position: relative; }
#start .l-card::before, #how-it-works .l-card::before, #methodology .l-card::before { content: ""; position: absolute;
  top: -1px; left: 20px; right: 20px; height: 2px; border-radius: 2px; opacity: .7;
  background: linear-gradient(90deg, var(--k-gold), rgba(245,181,68,0)); transform-origin: left; }

/* ---- buttons ---- */
[data-testid="stMain"] [data-testid^="stBaseButton"], [data-testid="stMain"] [data-testid^="stBaseLinkButton"] {
  transition: transform .25s var(--k-ease), box-shadow .25s var(--k-ease), background-color .25s var(--k-ease),
              border-color .25s var(--k-ease), color .25s var(--k-ease); }
[data-testid="stMain"] [data-testid="stBaseButton-primary"]:hover { box-shadow: 0 6px 22px rgba(245,181,68,.28); }
[data-testid="stMain"] [data-testid^="stBaseButton"] [data-testid="stIconMaterial"] { transition: transform .3s var(--k-ease); }

/* ---- map: state outline on hover (overlay drawn by the script) ---- */
.k-hl { fill: rgba(255,255,255,.12); stroke: var(--k-ink); stroke-width: 2.5px; stroke-linejoin: round;
  vector-effect: non-scaling-stroke;
  pointer-events: none; transition: opacity .18s var(--k-ease); }

@media (prefers-reduced-motion: no-preference) {
  [data-testid="stMain"] { scroll-behavior: smooth; }

  /* hero entrance: nav, photo, headline words, lede, actions, fine print */
  .l-nav { animation: k-fade .6s var(--k-ease) both; }
  .st-key-l_hero::before { animation: k-photo 1.6s var(--k-ease-out) .05s backwards; }
  .st-key-l_hero:hover::before { scale: 1.025; }
  .l-hero2 h1 .l-w { display: inline-block; animation: k-word .7s var(--k-ease-out) backwards;
    animation-delay: calc(.18s + var(--i) * 55ms); }
  .l-hero2 > p:not(.fine) { animation: k-rise .7s var(--k-ease-out) .62s backwards; }
  .st-key-l_hero_btns { animation: k-rise .6s var(--k-ease-out) .82s backwards; }
  .l-hero2 .fine { animation: k-fade .6s var(--k-ease) 1.05s backwards; }
  @supports (animation-timeline: scroll()) {  /* drift: compositor-driven, no scroll listener */
    .st-key-l_hero::before { animation: k-photo 1.6s var(--k-ease-out) .05s backwards, k-drift linear both;
      animation-timeline: auto, scroll(nearest); animation-range: normal, 0 100vh; }
  }

  /* hover motion */
  .l-card:hover, .l-stat:hover { transform: translateY(-3px); }
  .l-card:hover > .k-ms { transform: translateY(-2px) scale(1.08); }
  [data-testid="stMain"] [data-testid^="stBaseButton"]:hover,
  [data-testid="stMain"] [data-testid^="stBaseLinkButton"]:hover { transform: translateY(-1px); }
  [data-testid="stMain"] [data-testid^="stBaseButton"]:active { transform: translateY(0); }
  .st-key-l_open_top button:hover [data-testid="stIconMaterial"],
  .st-key-l_open_bottom button:hover [data-testid="stIconMaterial"],
  .st-key-l_map_open button:hover [data-testid="stIconMaterial"] { transform: translateX(4px); }

  /* scroll reveal: hidden only once the script has marked the page (html.k-anim), so no-JS stays visible */
  html.k-anim [data-r] { opacity: 0; }
  html.k-anim [data-r].is-in { opacity: 1; animation: k-rise .65s var(--k-ease-out) backwards;
    animation-delay: calc(var(--d, 0) * 90ms); }
  html.k-anim [data-r="fade"].is-in { animation-name: k-fade; }
  html.k-anim [data-r="map"].is-in { animation: k-settle .8s var(--k-ease-out) backwards; }
  html.k-anim #start .l-card::before, html.k-anim #how-it-works .l-card::before,
  html.k-anim #methodology .l-card::before { transform: scaleX(0); }
  html.k-anim #start .l-card.is-in::before, html.k-anim #how-it-works .l-card.is-in::before,
  html.k-anim #methodology .l-card.is-in::before { transform: scaleX(1);
    transition: transform .9s var(--k-ease-out) calc(.25s + var(--d, 0) * 220ms); }
}

@keyframes k-fade { from { opacity: 0; } }
@keyframes k-rise { from { opacity: 0; transform: translateY(14px); } }
@keyframes k-word { from { opacity: 0; transform: translateY(.38em); filter: blur(4px); } }
@keyframes k-photo { from { opacity: 0; scale: 1.08; clip-path: inset(9% 7% 13% 7% round 28px); }
  to { clip-path: inset(0 round 0); } }
@keyframes k-settle { from { opacity: 0; transform: scale(.975); } }
@keyframes k-drift { to { translate: 0 7%; } }
</style>"""

JS = r"""<script>
(() => {
  if (window.__klasoraMotion) { window.__klasoraMotion.scan(); return; }
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  const root = document.documentElement;
  const io = new IntersectionObserver((entries) => {
    for (const e of entries) {
      if (!e.isIntersecting) continue;
      io.unobserve(e.target);
      reveal(e.target);
    }
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0 });

  function reveal(el) {
    el.classList.add('is-in');
    el.querySelectorAll('[data-r]').forEach((u) => u.classList.add('is-in'));
    if (el.matches('.l-count')) countUp(el);
    el.querySelectorAll('.l-count').forEach(countUp);
    if (el.matches('[data-r="map"]')) sweepMap(el);
  }

  // Count each number in the figure up from zero, keeping its decimals and thousands separators, then put back the
  // server-rendered text verbatim. Ratio denominators (the "1" in "103:1") are left alone.
  const NUM = /\d[\d,]*(?:\.\d+)?/g;
  function countUp(el) {
    if (el.dataset.kCounted) return;
    el.dataset.kCounted = '1';
    const final = el.textContent;
    const parts = [];
    let last = 0, m;
    NUM.lastIndex = 0;
    while ((m = NUM.exec(final))) {
      parts.push(final.slice(last, m.index));
      if (final[m.index - 1] === ':') parts.push(m[0]);
      else parts.push({ v: parseFloat(m[0].replace(/,/g, '')), dp: (m[0].split('.')[1] || '').length,
                        sep: m[0].includes(',') });
      last = m.index + m[0].length;
    }
    parts.push(final.slice(last));
    if (!parts.some((p) => typeof p === 'object')) return;
    const fmt = (p, k) => (p.v * k).toLocaleString('en-US', { minimumFractionDigits: p.dp,
      maximumFractionDigits: p.dp, useGrouping: p.sep });
    const dur = 1400, t0 = performance.now();
    el.setAttribute('aria-label', final);
    const tick = (now) => {
      const t = Math.min(1, (now - t0) / dur), k = 1 - Math.pow(1 - t, 3);
      if (t >= 1) { el.textContent = final; el.removeAttribute('aria-label'); return; }
      el.textContent = parts.map((p) => (typeof p === 'object' ? fmt(p, k) : p)).join('');
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  // Map: states fade in north to south once the card is on screen; hovered state gets a gold outline.
  function sweepMap(card, tries = 0) {
    const paths = [...card.querySelectorAll('path.choroplethlocation')];
    if (!paths.length) { if (tries < 40) setTimeout(() => sweepMap(card, tries + 1), 150); return; }
    const gd = card.querySelector('.js-plotly-plot');
    if (!gd || gd.dataset.kSwept) return;
    gd.dataset.kSwept = '1';
    paths.map((p) => { const b = p.getBBox(); return [b.y + b.height / 2, p]; })
      .sort((a, b) => a[0] - b[0])
      .forEach(([, p], i) => p.animate([{ opacity: 0 }, { opacity: 1 }],
        { duration: 450, delay: 150 + i * 26, easing: 'cubic-bezier(.22,.61,.36,1)', fill: 'backwards' }));
  }

  function wireHover(gd) {
    if (gd.__kHover || typeof gd.on !== 'function') return;
    gd.__kHover = true;
    let hl = null;
    const drop = () => {
      if (!hl) return;
      const old = hl; hl = null;
      if (reduce.matches) { old.remove(); return; }
      old.style.opacity = '0';
      setTimeout(() => old.remove(), 200);
    };
    gd.on('plotly_hover', (ev) => {
      const pt = ev && ev.points && ev.points[0];
      if (!pt) return;
      const path = [...gd.querySelectorAll('path.choroplethlocation')]
        .find((p) => p.__data__ && p.__data__.i === pt.pointNumber);
      if (!path || (hl && hl.__src === path)) return;
      drop();
      const o = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      o.setAttribute('d', path.getAttribute('d'));
      if (path.getAttribute('transform')) o.setAttribute('transform', path.getAttribute('transform'));
      o.setAttribute('class', 'k-hl');
      o.__src = path;
      o.style.opacity = '0';
      path.parentNode.appendChild(o);
      requestAnimationFrame(() => { o.style.opacity = '1'; });
      hl = o;
    });
    gd.on('plotly_unhover', drop);
  }

  // Mark reveal units. A section's heading and copy rise first, then its cards with a small stagger.
  function scan() {
    const landing = !!document.querySelector('.l-nav');
    root.classList.toggle('k-anim', landing && !reduce.matches);
    if (!landing) return;
    const map = document.querySelector('.st-key-l_mapcard');
    if (map) {
      const gd = map.querySelector('.js-plotly-plot');
      if (gd) wireHover(gd);
      if (!map.dataset.r && !reduce.matches) { map.dataset.r = 'map'; io.observe(map); }
    }
    if (reduce.matches) return;
    document.querySelectorAll('[class*="st-key-l_rv_"]:not([data-r])').forEach((c) => {
      c.dataset.r = 'fade'; io.observe(c);
    });
    document.querySelectorAll('.l-section:not([data-k])').forEach((s) => {
      s.dataset.k = '1';
      if (s.closest('[data-r]')) { s.querySelectorAll('.l-count').forEach((n) => io.observe(n)); return; }
      [...s.children].forEach((c) => {
        if (c.classList.contains('l-grid')) {
          [...c.children].forEach((card, i) => { card.dataset.r = ''; card.style.setProperty('--d', i + 1); });
        } else { c.dataset.r = ''; }
      });
      io.observe(s);
    });
  }

  let queued = false;
  new MutationObserver(() => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => { queued = false; scan(); });
  }).observe(document.body, { childList: true, subtree: true });
  reduce.addEventListener('change', scan);
  window.__klasoraMotion = { scan };
  scan();
})();
</script>"""


def landing_motion() -> None:
    """Inject the landing page's motion layer. Call once, before the page content."""
    st.html(CSS)
    st.html(JS, unsafe_allow_javascript=True)


# ------------------------------------------------------------------------------------------------------------------
# Workspace motion (every page except the landing page, which has its own layer above).
#
# Streamlit re-runs the page on every widget change. Two facts about how it updates the DOM shape this layer:
#   * an st.html block whose HTML is unchanged keeps its DOM nodes, so a KPI node only appears again when its value
#     changed; the script tweens it from the value it showed last (keyed by page and KPI label) to the new one;
#   * a Plotly chart is unmounted and mounted again when its figure changes, so Plotly's own `layout.transition` never
#     runs. The script remembers each chart slot's last state (state fills, bar lengths) and animates the new chart
#     from it.
# Entrance motion runs only on the first render after a page change, never on ordinary re-runs, so moving a slider
# does not replay the page entrance. Every tween ends by restoring the exact server-rendered text: no figure shown at
# rest is ever computed in the browser.
# ------------------------------------------------------------------------------------------------------------------

APP_CSS = """<style>
:root { --k-ease: cubic-bezier(.22,.61,.36,1); --k-ease-out: cubic-bezier(.16,1,.3,1); }

/* ---- always on (state changes, not motion) ---- */
.k-card { transition: border-color .3s var(--k-ease), box-shadow .3s var(--k-ease), transform .3s var(--k-ease),
  background-color .3s var(--k-ease); }
.k-kpi:hover, .k-card.k-hov:hover { border-color: color-mix(in srgb, var(--k-gold) 45%, var(--k-line));
  box-shadow: 0 10px 26px rgba(0,0,0,.16); }
.k-kpi h4 .k-ms { transition: color .3s var(--k-ease), transform .3s var(--k-ease); }
.k-kpi:hover h4 .k-ms { color: var(--k-gold); }
.k-chip { transition: border-color .25s var(--k-ease), color .25s var(--k-ease), background-color .25s var(--k-ease); }
[data-testid="stMain"] [data-testid^="stBaseButton"], [data-testid="stMain"] [data-testid^="stBaseLinkButton"] {
  transition: transform .22s var(--k-ease), box-shadow .22s var(--k-ease), background-color .22s var(--k-ease),
              border-color .22s var(--k-ease), color .22s var(--k-ease); }
[data-testid="stMain"] [data-testid="stBaseButton-primary"]:hover { box-shadow: 0 6px 20px rgba(245,181,68,.26); }
[data-testid="stButtonGroup"] button { transition: background-color .25s var(--k-ease), color .25s var(--k-ease),
  border-color .25s var(--k-ease), box-shadow .25s var(--k-ease); }
[data-baseweb="tab"] { transition: color .25s var(--k-ease); }
[data-testid="stSidebarNavLink"] { position: relative; transition: background-color .25s var(--k-ease); }
[data-testid="stSidebarNavLink"]::before { content: ""; position: absolute; left: 0; top: 22%; bottom: 22%; width: 3px;
  border-radius: 3px; background: var(--k-gold); transform: scaleY(0); transition: transform .35s var(--k-ease-out); }
[data-testid="stSidebarNavLink"][aria-current="page"]::before { transform: scaleY(1); }
.k-hl { fill: rgba(255,255,255,.12); stroke: var(--k-ink); stroke-width: 2.5px; stroke-linejoin: round;
  vector-effect: non-scaling-stroke; pointer-events: none; transition: opacity .18s var(--k-ease); }

/* budget / allocation meter (components.ui.meter) */
.k-meter { height: 10px; border-radius: 6px; background: var(--k-s3); overflow: hidden; display: flex; }
.k-meter > span { display: block; height: 100%; }
.k-meter > .a { background: var(--k-gold); } .k-meter > .b { background: var(--k-teal); }
.k-legend { display: flex; gap: 14px; flex-wrap: wrap; font-size: 13px; color: var(--k-muted); margin-top: 8px; }
.k-legend i { display: inline-block; width: 9px; height: 9px; border-radius: 2px; margin-right: 6px; }
.k-diff { display: flex; flex-wrap: wrap; gap: 6px 18px; align-items: baseline; font-size: 14px; color: var(--k-muted); }
.k-diff b { font-family: 'JetBrains Mono', monospace; font-weight: 600; font-variant-numeric: tabular-nums; }

/* skeletons Streamlit shows while a page loads: one restrained sweep */
[data-testid="stSkeleton"] { position: relative; overflow: hidden; }

@media (prefers-reduced-motion: no-preference) {
  [data-testid="stMain"] { scroll-behavior: smooth; }
  .k-kpi:hover, .k-card.k-hov:hover { transform: translateY(-2px); }
  .k-kpi:hover h4 .k-ms { transform: translateY(-1px) scale(1.08); }
  [data-testid="stMain"] [data-testid^="stBaseButton"]:hover,
  [data-testid="stMain"] [data-testid^="stBaseLinkButton"]:hover { transform: translateY(-1px); }
  [data-testid="stMain"] [data-testid^="stBaseButton"]:active { transform: translateY(0); }

  /* page entrance: hidden only after the script has marked an element, so no-JS renders normally */
  .k-pre { opacity: 0; }
  /* expander bodies and new alerts ease in when they appear */
  [data-testid="stExpanderDetails"] { animation: k-rise .4s var(--k-ease-out) both; }
  [data-testid="stSkeleton"]::after { content: ""; position: absolute; inset: 0;
    background: linear-gradient(100deg, transparent 30%, rgba(255,255,255,.06) 50%, transparent 70%);
    animation: k-sheen 1.6s var(--k-ease) infinite; }
  /* a KPI whose value just changed: one soft gold ring, no colour judgement on the direction */
  .k-card.k-flash { animation: k-flash 1.1s var(--k-ease) 1; }
}
@media print { .k-pre { opacity: 1 !important; } }
@keyframes k-rise { from { opacity: 0; transform: translateY(10px); } }
@keyframes k-sheen { from { transform: translateX(-100%); } to { transform: translateX(100%); } }
@keyframes k-flash { 0% { box-shadow: 0 0 0 0 rgba(245,181,68,0); }
  25% { box-shadow: 0 0 0 3px rgba(245,181,68,.35); } 100% { box-shadow: 0 0 0 0 rgba(245,181,68,0); } }
</style>"""

APP_JS = r"""<script>
(() => {
  if (window.__klasoraApp) { window.__klasoraApp.scan(); return; }
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  const EASE = 'cubic-bezier(.16,1,.3,1)';
  let path = null, enterUntil = 0;
  let values = new Map();   // page|kpi label -> last text shown
  let slots = new Map();    // page|chart index -> last chart state
  const still = () => reduce.matches || !!document.querySelector('.l-nav');  // landing page has its own layer

  // ---------- numbers: tween between two server-rendered strings, then restore the final string exactly ----------
  const NUM = /\d[\d,]*(?:\.\d+)?/g;
  function tokens(s) {
    const out = []; let last = 0, m; NUM.lastIndex = 0;
    while ((m = NUM.exec(s))) {
      out.push(s.slice(last, m.index));
      if (s[m.index - 1] === ':') out.push(m[0]);   // ratio denominators ("48.7:1") stay put
      else out.push({ v: parseFloat(m[0].replace(/,/g, '')), dp: (m[0].split('.')[1] || '').length,
                      sep: m[0].includes(',') });
      last = m.index + m[0].length;
    }
    out.push(s.slice(last));
    return out;
  }
  function tween(el, from, to, dur) {
    const a = tokens(to), b = from == null ? null : tokens(from);
    const nums = a.filter((p) => typeof p === 'object');
    if (!nums.length) return false;
    const bn = b && b.filter((p) => typeof p === 'object');
    if (b && bn.length !== nums.length) return false;   // different shape: show the new text as it is
    let j = 0;
    a.forEach((p) => { if (typeof p === 'object') p.f = b ? bn[j++].v : 0; });
    if (a.every((p) => typeof p !== 'object' || p.f === p.v)) return false;
    const fmt = (p, k) => (p.f + (p.v - p.f) * k).toLocaleString('en-US',
      { minimumFractionDigits: p.dp, maximumFractionDigits: p.dp, useGrouping: p.sep });
    const t0 = performance.now();
    el.setAttribute('aria-label', to);
    const tick = (now) => {
      const t = Math.min(1, (now - t0) / dur), k = 1 - Math.pow(1 - t, 3);
      if (t >= 1 || !el.isConnected) { el.textContent = to; el.removeAttribute('aria-label'); return; }
      el.textContent = a.map((p) => (typeof p === 'object' ? fmt(p, k) : p)).join('');
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
    return true;
  }
  const valueKey = (el, i) => {
    const h = el.closest('.k-kpi')?.querySelector('h4');
    return path + '|' + (h ? h.textContent.trim() : el.dataset.kKey || 'v' + i);
  };

  // ---------- entrance: one IntersectionObserver, staggered per batch, only for the first render of a page ----------
  const io = new IntersectionObserver((entries) => {
    const vis = entries.filter((e) => e.isIntersecting).map((e) => e.target);
    vis.sort((x, y) => { const a = x.getBoundingClientRect(), b = y.getBoundingClientRect();
      return (a.top - b.top) || (a.left - b.left); });
    vis.forEach((el, i) => { io.unobserve(el); enter(el, Math.min(i, 8) * 60); });
  }, { rootMargin: '0px 0px -6% 0px' });

  function enter(el, delay) {
    el.classList.remove('k-pre');
    el.animate([{ opacity: 0, transform: 'translateY(12px)' }, { opacity: 1, transform: 'none' }],
      { duration: 560, delay, easing: EASE, fill: 'backwards' });
    el.querySelectorAll('.k-val[data-k-wait]').forEach((v) => {
      delete v.dataset.kWait; setTimeout(() => tween(v, null, v.textContent, 900), delay + 80);
    });
  }

  const ENTER = '.k-head, .k-sub, .k-grid > .k-card, .k-card, [data-testid="stPlotlyChart"], [data-testid="stDataFrame"], '
    + '[data-testid="stExpander"], [data-testid="stAlert"], [data-testid="stChatMessage"], .st-key-k_enter';
  function markEntrance() {
    document.querySelectorAll('[data-testid="stMain"] :is(' + ENTER + '):not([data-ke])').forEach((el) => {
      el.dataset.ke = '1';
      if (el.parentElement.closest('[data-ke="in"]')) return;  // inside something that already enters
      el.dataset.ke = 'in';
      el.classList.add('k-pre');
      io.observe(el);
    });
  }
  function markChat() {  // messages added after the page settled (Ask Klasora) ease in as they arrive
    document.querySelectorAll('[data-testid="stChatMessage"]:not([data-ke])').forEach((el) => {
      el.dataset.ke = '1';
      el.animate([{ opacity: 0, transform: 'translateY(10px)' }, { opacity: 1, transform: 'none' }],
        { duration: 420, easing: EASE, fill: 'backwards' });
    });
  }

  // ---------- KPI values ----------
  function scanValues(entering) {
    document.querySelectorAll('[data-testid="stMain"] :is(.k-val, .k-step .big, [data-k-key]):not([data-kv])')
      .forEach((el, i) => {
        el.dataset.kv = '1';
        if (el.matches('.k-meter')) return meter(el);
        const key = valueKey(el, i), now = el.textContent, before = values.get(key);
        values.set(key, now);
        if (still()) return;
        if (before == null) { if (entering && el.closest('.k-pre')) el.dataset.kWait = '1'; return; }
        if (before !== now && tween(el, before, now, 650)) {
          const card = el.closest('.k-card');
          if (card) { card.classList.remove('k-flash'); void card.offsetWidth; card.classList.add('k-flash'); }
        }
      });
  }
  // a meter's segments slide from the widths it showed last time
  function meter(el) {
    const key = path + '|' + el.dataset.kKey;
    const now = [...el.children].map((s) => s.style.width), before = values.get(key);
    values.set(key, now);
    if (still()) return;
    [...el.children].forEach((s, i) => s.animate([{ width: before ? before[i] || '0%' : '0%' }, { width: now[i] }],
      { duration: before ? 600 : 900, easing: EASE, delay: before ? 0 : 250 }));
  }

  // ---------- charts ----------
  function plotState(gd) {
    const fills = new Map(), bars = new Map();
    gd.querySelectorAll('path.choroplethlocation').forEach((p, i) => {
      fills.set(p.__data__?.loc ?? i, getComputedStyle(p).fill);
    });
    gd.querySelectorAll('.barlayer .trace').forEach((t, ti) => t.querySelectorAll('.point path').forEach((p, pi) => {
      const b = p.getBBox(); bars.set(ti + ':' + pi, [b.width, b.height]);
    }));
    return { fills, bars };
  }
  function orient(trace) {
    const tr = trace.__data__?.[0]?.trace || {};
    const vals = (tr.orientation === 'h' ? tr.x : tr.y) || [];
    return { h: tr.orientation === 'h', neg: Array.from(vals).some((v) => v < 0) };
  }
  function growBars(gd, prev) {
    gd.querySelectorAll('.barlayer .trace').forEach((t, ti) => {
      const o = orient(t);
      t.querySelectorAll('.point path').forEach((p, pi) => {
        const b = p.getBBox(), len = o.h ? b.width : b.height;
        const old = prev && prev.get(ti + ':' + pi);
        if (o.neg || !len) { p.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 400, fill: 'backwards' }); return; }
        const from = old ? Math.min(3, (o.h ? old[0] : old[1]) / len) : 0;
        if (old && Math.abs(from - 1) < 0.005) return;
        p.style.transformBox = 'fill-box';
        p.style.transformOrigin = o.h ? '0% 50%' : '50% 100%';
        p.animate([{ transform: (o.h ? 'scaleX(' : 'scaleY(') + from + ')' }, { transform: 'none' }],
          { duration: old ? 550 : 800, delay: old ? 0 : 60 + pi * 35, easing: EASE, fill: 'backwards' });
      });
    });
  }
  function drawLines(gd, fast) {
    gd.querySelectorAll('.scatterlayer .js-line').forEach((l, i) => {
      if (getComputedStyle(l).strokeDasharray !== 'none' || !l.getTotalLength) return;  // dashed lines just fade
      const len = l.getTotalLength(); if (!len) return;
      l.style.strokeDasharray = len;
      l.animate([{ strokeDashoffset: len }, { strokeDashoffset: 0 }],
        { duration: fast ? 550 : 1100, delay: i * 90, easing: 'cubic-bezier(.65,0,.35,1)', fill: 'backwards' })
        .finished.then(() => { l.style.strokeDasharray = ''; }).catch(() => {});
    });
    gd.querySelectorAll('.scatterlayer .points path').forEach((p) =>
      p.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 400, delay: fast ? 200 : 650, fill: 'backwards' }));
  }
  function sweepMap(gd) {
    const ps = [...gd.querySelectorAll('path.choroplethlocation')];
    const n = ps.length;
    ps.map((p) => { const b = p.getBBox(); return [b.y + b.height / 2, p]; }).sort((a, b) => a[0] - b[0])
      .forEach(([, p], i) => p.animate([{ opacity: 0 }, { opacity: 1 }],
        { duration: 420, delay: 120 + (i / n) * 700, easing: 'cubic-bezier(.22,.61,.36,1)', fill: 'backwards' }));
  }
  function recolour(gd, old) {  // same map, new indicator: each state moves from its old colour to its new one
    gd.querySelectorAll('path.choroplethlocation').forEach((p, i) => {
      const a = old.get(p.__data__?.loc ?? i), b = getComputedStyle(p).fill;
      if (a && a !== b) p.animate([{ fill: a }, { fill: b }], { duration: 550, easing: 'cubic-bezier(.22,.61,.36,1)' });
    });
  }
  function wireHover(gd) {
    if (gd.__kHover || typeof gd.on !== 'function') return;
    gd.__kHover = true;
    let hl = null;
    const drop = () => {
      if (!hl) return;
      const old = hl; hl = null;
      if (reduce.matches) { old.remove(); return; }
      old.style.opacity = '0'; setTimeout(() => old.remove(), 200);
    };
    gd.on('plotly_hover', (ev) => {
      const pt = ev && ev.points && ev.points[0];
      if (!pt) return;
      const src = [...gd.querySelectorAll('path.choroplethlocation')]
        .find((p) => p.__data__ && p.__data__.i === pt.pointNumber);
      if (!src || (hl && hl.__src === src)) return;
      drop();
      const o = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      o.setAttribute('d', src.getAttribute('d'));
      if (src.getAttribute('transform')) o.setAttribute('transform', src.getAttribute('transform'));
      o.setAttribute('class', 'k-hl'); o.__src = src; o.style.opacity = '0';
      src.parentNode.appendChild(o);
      requestAnimationFrame(() => { o.style.opacity = '1'; });
      hl = o;
    });
    gd.on('plotly_unhover', drop);
  }
  const chartIO = new IntersectionObserver((entries) => {
    for (const e of entries) {
      if (!e.isIntersecting) continue;
      chartIO.unobserve(e.target);
      const gd = e.target;
      if (gd.querySelector('path.choroplethlocation')) sweepMap(gd);
      growBars(gd, null); drawLines(gd, false);
    }
  }, { rootMargin: '0px 0px -10% 0px' });

  function scanCharts() {
    const all = [...document.querySelectorAll('[data-testid="stMain"] .js-plotly-plot')];
    all.forEach((gd, idx) => {
      if (!gd.querySelector('.main-svg')) return;                 // not drawn yet; a later mutation brings us back
      if (gd.querySelector('.geolayer') && !gd.querySelector('path.choroplethlocation')) return;  // geo still drawing
      wireHover(gd);
      if (gd.dataset.kc) return;
      gd.dataset.kc = '1';
      const key = path + '|' + idx, prev = slots.get(key);
      requestAnimationFrame(() => {
        slots.set(key, plotState(gd));
        if (still()) return;
        if (prev) {  // the same chart slot was redrawn: carry the old state into the new one
          if (prev.fills.size) recolour(gd, prev.fills);
          if (prev.bars.size) growBars(gd, prev.bars);
          else if (gd.querySelector('.scatterlayer .js-line') && !gd.querySelector('.geo')) drawLines(gd, true);
        } else chartIO.observe(gd);
      });
    });
  }

  function scan() {
    if (location.pathname !== path) {
      path = location.pathname; enterUntil = performance.now() + 2500;
      values = new Map(); slots = new Map();
    }
    if (document.querySelector('.l-nav')) return;  // the landing layer handles its own map
    const entering = performance.now() < enterUntil;
    if (entering && !reduce.matches) markEntrance(); else if (!reduce.matches) markChat();
    scanValues(entering);
    scanCharts();
  }

  let queued = false;
  new MutationObserver(() => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => { queued = false; scan(); });
  }).observe(document.body, { childList: true, subtree: true });
  window.__klasoraApp = { scan };
  scan();
})();
</script>"""


def app_motion() -> None:
    """Inject the workspace motion layer (all pages). Call once per run from the router."""
    st.html(APP_CSS)
    st.html(APP_JS, unsafe_allow_javascript=True)
