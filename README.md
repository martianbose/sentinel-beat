# sentinel-beat

Zone-level early-warning and constrained co-dispatch prototype combining deterministic event
replay, fault-aware feature attribution, OR-Tools CP-SAT optimization, hash-chained JSONL audit
logging, and hard operational guardrails.

## Overview

sentinel-beat is a spatial-zone early-warning and constrained co-dispatch prototype designed to help law enforcement anticipate and prepare for emerging operational pressures, maintain security, and mitigate crime—supporting police and public-security coordinators with situational awareness and beat-level coverage balancing by translating noisy, multi-source telemetry into transparent, auditable, human-in-the-loop dispatch proposals. Rather than evaluating individuals, maintaining watchlists, or automating enforcement, it operates strictly at aggregated zone and beat levels while preserving telemetry uncertainty as explicit quality flags.

### How the Pipeline Works

1. **Deterministic Replay (`replay/harness.py`)**: Replays synthetic event streams
   (`venue_egress`, `transit`, `call_311`) with seeded fault injection (delays, dropouts, alert
   storms) and computes an order-invariant SHA-256 fingerprint.
2. **Fault-Aware Attribution (`src/features/`)**: Aggregates zone-level signals against a
   reference timestamp, surfaces explicit staleness, dropout, and storm flags instead of silent
   imputation, dampens attribution on degraded feeds, and bounds scores to `[0.0, 1.0]`.
3. **Constrained Co-Dispatch (`src/dispatch/cpsat_optimizer.py`)**: Allocates `patrol`,
   `traffic`, and `crisis_co_dispatch` units via `ortools.sat.python.cp_model` with beat
   coverage floors, per-cell anti-stacking caps, and hard eligibility gates (including blocking
   crisis co-dispatch when weapons flags are present).
4. **Tamper-Evident Audit Logging (`src/dispatch/audit.py`)**: Appends Pydantic v2 validated
   JSONL records linked by cryptographic previous-entry hashes with chain verification.

### Guardrails

- **Zone-level scope only**: No person-level risk scores, watchlists, or biometric profiling.
- **Explicit uncertainty**: Stale feeds, dropouts, and storms remain visible as flags rather than
  silent imputations.
- **Human-in-the-loop authority**: Dispatch outputs are decision-support proposals requiring
  operator confirmation.

## Architecture

```mermaid
flowchart LR
    A["Synthetic Event Streams<br/>venue_egress · transit · call_311"] --> B["Deterministic Replay<br/>replay/harness.py<br/>Canonical SHA-256 Fingerprint"]
    B --> C["Fault-Aware Features<br/>src/features/<br/>Staleness, Dropout & Storm Flags<br/>Bounded Attribution"]
    C --> D["CP-SAT Co-Dispatch Solver<br/>src/dispatch/cpsat_optimizer.py<br/>Beat Floors · Anti-Stacking Caps<br/>Eligibility Gates"]
    D --> E["Human Operator Review<br/>Decision-Support Proposal"]
    D --> F["Hash-Chained Audit Log<br/>src/dispatch/audit.py<br/>Pydantic v2 JSONL Chain"]
