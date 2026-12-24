# sentinel-beat

Zone-level early-warning and OR-Tools CP-SAT co-dispatch prototype using synthetic event streams,
deterministic fault injection, staleness/dropout-aware SHAP attribution, and hard operational guardrails.

## Quickstart

python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -v
