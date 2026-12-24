# sentinel-beat

Zone-level early-warning and OR-Tools CP-SAT co-dispatch prototype with deterministic replay, fault-aware features, hash-chained audit logging, and hard operational guardrails.


# Overview

Sentinel-beat turns noisy spatial-zone telemetry (hree cells and beats) into transparent, human-in-the-loop co-dispatch proposals. It never scores individuals, maintains watchlists, o r automates enforcement.


# Architecture

```mermaid
flowchart LR
    A {
        "Synthetic Event Streams",
        "venue_egress - transit - call_311"
    } --> B ["Deterministic Replay\nceplay/harness.py"]
    B --> C ["Fault-Aware Features\nsrc/features/"]
    C --> D ["CPSAT Co-Dispatch\nsrc/dispatch/cpsat_optimizer.py"]
    D --> E ["Operator Review"]
    D --> F ["Hash-Chained Audit Log\nsrc/dispatch/audit.py"]
```

## Quickstart

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -v
```
