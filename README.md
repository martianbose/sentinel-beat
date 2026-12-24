# sentinel-beat

Zone-level early-warning and OR-Tools CP-SAT co-dispatch prototype using synthetic event streams, deterministic fault injection, and hard operational guardrails.


# Overview

Sentinel-beat combines deterministic replay (replay/harness.py), fault-aware features (src/features/), CPSAT optimization (src/dispatch/cpsat_optimizer.py), and hash-chained audit logging (src/dispatch/audit.py).

## Quickstart

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -v
```
