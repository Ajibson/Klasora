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
@keyframes k-photo { from { opacity: 0; scale: 1.08; } }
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
