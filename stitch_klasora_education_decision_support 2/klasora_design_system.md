---
name: "Klasora — Dawn Civic-Tech Design System"
description: "Pre-dawn navy and warm-paper dual-theme design system with luminous dawn-gold accents, tabular monospace metrics, and color-blind-safe sequential data scales for Nigeria education planning."
---

## Overview

**Klasora** ("Where every classroom finds its light") is a decision-support system for Nigerian state and federal education officials (UBEC and State Universal Basic Education Boards). Its aesthetic is **hopeful, authoritative, and warm civic-tech**—combining a deep pre-dawn navy canvas with a restrained indigo-to-amber-gold dawn accent and a matching warm off-white paper mode for printing and presenting.

The interface is built for **projector-distance legibility** in live briefings and hackathon demos: generous 16px+ body copy, 40px+ tabular key numbers, 44px minimum touch targets, and WCAG AA contrast across both dark and light modes. It avoids generic SaaS purple-on-white templates, stock photography, pie charts, 3D charts, rainbow maps, and dense tables as hero elements.

## Colors

Klasora anchors its visual identity in a **Pre-Dawn Navy** dark canvas (`#0B1220` to `#111B2E`) paired with a **Warm Off-White Paper** light mode (`#FAF7F2`) for printed briefs and daytime presentations.

- **Dawn Gradient Accent:** A signature linear gradient from deep indigo (`#4338CA`) through warm amber (`#F5B544`) to soft gold (`#FCBB49`), used sparingly on active focus states, primary callouts, and the subtle sunrise glow behind the Klasora mark—never as a full-page background wash.
- **Sequential Data Scale (Color-Blind Safe):** Cool teal (`#0D9488`, well served) → light teal (`#4CBCAF`) → sand (`#E8C589`) → hot amber (`#F5B544`) → coral (`#E05252`, most underserved). Every data color must always be paired with a text label, numeric figure, or icon—never color alone.
- **Trust & Provenance Tokens:** Amber (`#F5B544` / `secondary`) highlights "Synthetic data" badges; slate neutral chips carry "Source" and "Data vintage: 2022" metadata.

```yaml
colors:
  pre-dawn-navy: "#0B1220"
  pre-dawn-surface: "#111B2E"
  dawn-indigo: "#4338CA"
  dawn-gold: "#F5B544"
  warm-paper: "#FAF7F2"
  scale-well-served: "#0D9488"
  scale-moderate: "#4CBCAF"
  scale-sand: "#E8C589"
  scale-underserved: "#F5B544"
  scale-critical: "#E05252"
  light:
    primary: "#2A14B4"
    on-primary: "#FFFFFF"
    primary-container: "#4338CA"
    on-primary-container: "#C1BEFF"
    secondary: "#7F5700"
    on-secondary: "#FFFFFF"
    secondary-container: "#FFBE4C"
    on-secondary-container: "#724D00"
    tertiary: "#00423C"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#005C54"
    on-tertiary-container: "#69D6C9"
    error: "#AF2E32"
    on-error: "#FFFFFF"
    error-container: "#FFDAD7"
    on-error-container: "#8D131D"
    background: "#FAF7F2"
    on-background: "#111B2E"
    surface: "#FAF7F2"
    surface-dim: "#E8E2D5"
    surface-bright: "#FFFFFF"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F5F1EA"
    surface-container: "#EFEAE0"
    surface-container-high: "#E8E2D5"
    surface-container-highest: "#DFD8C8"
    on-surface: "#111B2E"
    surface-variant: "#E4E0F3"
    on-surface-variant: "#464554"
    outline: "#777586"
    outline-variant: "#C7C4D7"
    inverse-surface: "#273044"
    inverse-on-surface: "#EDF0FF"
    inverse-primary: "#C3C0FF"
    sand: "#7C5800"
    on-sand: "#FFFFFF"
    sand-container: "#FFDEA7"
    on-sand-container: "#271900"
  dark:
    primary: "#C3C0FF"
    on-primary: "#1F00A4"
    primary-container: "#4338CA"
    on-primary-container: "#C1BEFF"
    secondary: "#FCBB49"
    on-secondary: "#432C00"
    secondary-container: "#BF8612"
    on-secondary-container: "#2C1C00"
    tertiary: "#6BD8CB"
    on-tertiary: "#003732"
    tertiary-container: "#005C54"
    on-tertiary-container: "#69D6C9"
    error: "#FFB3AF"
    on-error: "#68000E"
    error-container: "#8D131D"
    on-error-container: "#FFDAD7"
    background: "#0B1220"
    on-background: "#D9E2FD"
    surface: "#0B1220"
    surface-dim: "#070D18"
    surface-bright: "#263452"
    surface-container-lowest: "#060B14"
    surface-container-low: "#111B2E"
    surface-container: "#162138"
    surface-container-high: "#1D2A45"
    surface-container-highest: "#263452"
    on-surface: "#D9E2FD"
    surface-variant: "#464554"
    on-surface-variant: "#C7C4D7"
    outline: "#918FA0"
    outline-variant: "#303D57"
    inverse-surface: "#D9E2FD"
    inverse-on-surface: "#273044"
    inverse-primary: "#5148D7"
    sand: "#F7BD48"
    on-sand: "#412D00"
    sand-container: "#5E4200"
    on-sand-container: "#FFDEA7"
```

## Typography

Klasora uses a three-family typographic system tuned for projector clarity and tabular alignment:

- **Headlines (`Plus Jakarta Sans`):** Geometric humanist sans-serif with open apertures and authoritative presence.
- **Body & UI (`Inter`):** High-legibility neo-grotesque for body copy (16px minimum for projector readability), labels, and controls.
- **Metrics & Data (`JetBrains Mono`):** Tabular monospace (`font-variant-numeric: tabular-nums`) for all KPI figures (40px+ for primary metrics), ratios, budgets, and tool-call traces so columns and deltas align cleanly.
- **Iconography:** Thin 1.5px stroke line icons (`Material Symbols Outlined` at weight 300, or custom 1.5px stroke SVGs for the Klasora compass-sunrise-window mark).

```yaml
typography:
  display-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 44px
    fontWeight: 700
    lineHeight: 50px
    letterSpacing: -0.75px
  display-lg-mobile:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 30px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.5px
  metric-xl:
    fontFamily: "JetBrains Mono"
    fontSize: 48px
    fontWeight: 700
    lineHeight: 54px
    letterSpacing: -1px
  metric-xl-mobile:
    fontFamily: "JetBrains Mono"
    fontSize: 32px
    fontWeight: 700
    lineHeight: 38px
    letterSpacing: -0.5px
  metric-lg:
    fontFamily: "JetBrains Mono"
    fontSize: 40px
    fontWeight: 600
    lineHeight: 46px
    letterSpacing: -0.75px
  metric-lg-mobile:
    fontFamily: "JetBrains Mono"
    fontSize: 28px
    fontWeight: 600
    lineHeight: 34px
    letterSpacing: -0.5px
  headline-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 28px
    fontWeight: 600
    lineHeight: 34px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: 0px
  title-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Inter"
    fontSize: 18px
    fontWeight: 400
    lineHeight: 27px
    letterSpacing: 0px
  body-md:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Inter"
    fontSize: 15px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0.1px
  label-md:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0.25px
  mono-md:
    fontFamily: "JetBrains Mono"
    fontSize: 15px
    fontWeight: 500
    lineHeight: 22px
    letterSpacing: 0px
  mono-sm:
    fontFamily: "JetBrains Mono"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0px
```

## Layout & Spacing

Klasora targets **desktop (1280px–1440px) and large tablet (1024px)** viewports, with responsive reflow for laptop projectors. A 12-column fluid grid with 24px gutters and 32px page margins keeps the map, KPI strip, scenario controls, and AI assistant balanced without crowding.

- **Touch & Click Targets:** All interactive controls (buttons, sliders, toggles, map drill-downs, chips) enforce a minimum **44px** height/hit target.
- **8px Spacing Grid:** Built on an 8px base unit (with 4px micro-step) to separate internal component padding from section-level breathing room.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 48px
  page-margin: 32px
```

## Elevation & Depth

Klasora uses **tonal surface layering + soft 1px slate borders** rather than heavy drop shadows. In dark mode, cards step cleanly from `#0B1220` (canvas) to `#111B2E` (`surface-container-low`) and `#162138` (`surface-container`), framed by `1px solid` low-contrast slate borders (`outline-variant`). Active elements, selected states, and the Klasora logo receive a subtle, restrained dawn-gold or indigo ambient glow (`0 0 24px rgba(245, 181, 68, 0.14)`). Focus rings are crisp 2px outlines in `dawn-gold` or `primary` with 2px offset for keyboard and projector visibility.

## Shapes

Cards and primary panels use **12px–16px** rounded corners (`md: 12px`, `lg: 16px`) for an approachable civic-tech feel. Chips, trust badges, and primary action buttons use pill or `8px` (`DEFAULT`) radii.

```yaml
rounded:
  sm: 6px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  xl: 20px
  full: 9999px
```

## Motion & Micro-interaction

Motion is calm, purposeful, and informative—never decorative.

- **Number Count-Up:** Primary KPIs animate smoothly over 600ms on initial load to draw attention to scale.
- **Map Region Reveal:** Choropleth states fade in staggered by severity (most underserved first) over 350ms.
- **Logo Sunrise Glow:** A slow, subtle 6000ms breathing dawn-gold glow behind the Klasora compass-sunrise mark.
- **Accessibility:** All animations respect `prefers-reduced-motion: reduce`.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 280ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  metric-countup:
    duration: 600ms
    delay: 80ms
    timingFunction: cubic-bezier(0.16, 1, 0.3, 1)
  map-reveal:
    duration: 350ms
    delay: 40ms
    timingFunction: ease-out
  sunrise-glow:
    duration: 6000ms
    delay: 0ms
    timingFunction: ease-in-out
```

## Voice & Content Strategy

- **Tone of Voice:** Clear, plain-spoken, authoritative, and hopeful. Writes for busy senior officials—never academic jargon or statistical obscurity. Example: *"Sending 1,400 teachers to Kano reduces the learner-teacher ratio from 88:1 to 71:1."*
- **Capitalisation:** Sentence case for headings, labels, and buttons (`Run allocation`, `View LGA breakdown`). Proper nouns and acronyms (`UBEC`, `SUBEB`, `LGA`, `Kano`) stay capitalised.
- **Trust & Transparency:** Every modelled or projected figure carries a `Source` chip, a `Data vintage: 2022` tag where applicable, and an amber `Synthetic data` badge whenever placeholder or modelled output is displayed.
- **Numbers & Ratios:** Always use `JetBrains Mono` with `tabular-nums`, comma-separated thousands (`194,876`), compact millions (`10.2M`), and explicit ratio notation (`53.8:1`).

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Navigation Shell (8 items in order):** `Command Centre`, `Global Lens`, `Retention and Gender`, `Scenario Planner`, `Sustainability Targeting`, `Ask Klasora`, `Impact`, `Data and Method`
- **Badge & Chip** → `@components/badge.html` — `badge-source`, `badge-vintage`, `badge-synthetic`, `badge-success`, `badge-error`, `badge-numeric`, `badge-dot`, `badge-quality-carried-forward`, `badge-quality-sparse`, `badge-quality-proxy`, `badge-quality-synthetic`, `chip-targeting-score`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card & Data Visuals** → `@components/card.html` — `card-elevated`, `card-action`, `card-assistant`, `card-interactive`, `card-interactive-2`, `card-peer-comparison`, `card-gap-gauge`, `card-pipeline-funnel`
- **Slider** → `@components/slider.html` — `slider-continuous`, `slider-discrete`, `slider-range`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`
