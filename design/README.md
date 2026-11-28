# Design

`stitch/` is the Google Stitch export of Klasora's "Dawn Civic-Tech" design system that the app follows:
`klasora_design_system.md` (colour tokens, typography, spacing, components, data-quality badges) and one
`code.html` mock-up per screen.

The app does not load these files at runtime. Its tokens and layouts are implemented in
`.streamlit/config.toml` and `app/components/ui.py`. Numbers shown in the mock-ups are design placeholders;
the app shows sourced figures (see `data/SOURCES.md`).
