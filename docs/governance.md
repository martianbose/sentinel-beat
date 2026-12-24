# Governance & Operational Guardrails

- **Zone-level only:** No individual/person-level risk scoring, watchlist generation, or biometric profiling.
- **Synthetic-first:** Default workflows use synthetic/replay streams with explicit fault flags (`stale_feed`, `dropout_imputed`, `storm_flagged`).
- **Human-in-the-loop:** Dispatch recommendations are decision-support proposals requiring dispatcher confirmation and immutable audit logging.
