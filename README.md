# Klasora

*Where every classroom finds its light.*

**Team Future Imagined** · 10Analytics Global Hackathon 2026 · SDG 12 (Responsible Consumption and Production) · Education track

Klasora is a decision-support tool for Nigerian education planners. It finds where out-of-school children are and where public primary teachers and classrooms are scarce or idle. It then recommends where to deploy new teachers and classrooms, and where to redeploy existing ones, to reach the most children per naira. Officials can ask questions in plain English. An AI agent answers by calling a deterministic optimiser and shows every step of its working.

> 🚧 Work in progress during the hackathon. This README will be completed before submission.

## Quickstart (5 minutes)

```bash
git clone <repo-url> klasora && cd klasora
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # optional: add ANTHROPIC_API_KEY for live agent mode
streamlit run app/streamlit_app.py
```

The app runs fully in **offline mode** without an API key.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Data integrity

- Every number traces to [`data/SOURCES.md`](data/SOURCES.md) or a documented calculation.
- Modelled or synthetic values are stored in clearly labelled columns (`synthetic_` prefix, `is_modelled` flag) and are flagged in the app and the deck.
- Outputs are scenarios under stated assumptions, not predictions.

## Project plan

See [PLAN.md](PLAN.md) and the running [STATUS.md](STATUS.md).
