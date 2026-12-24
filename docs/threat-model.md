# Threat Model - sentinel-beat

## Scope
Zone-level (H3) synthetic replay, staleness-aware SHAP attribution, OR-Tools CP-SAT co-dispatch,
and dispatcher-confirmed audit logging. No person-level risk scoring or automated execution.

## Threats and Mitigations
1. **Telemetry and 311 Storm Injection**: Synthetic spikes skewing escalation scores.
   - Mitigation: `storm_flagged` dampener, `stale_feed` discount, deterministic replay fingerprints.
2. **Crisis Co-Dispatch Eligibility Bypass**: Assigning crisis units to weapons-flagged cells.
   - Mitigation: Hard CP-SAT upper-bound zeroing (`require_crisis_eligibility=True`) plus constraint tests.
3. **Anti-Stacking and Beat Starvation**: Over-concentrating patrols or leaving beats below floor.
   - Mitigation: `max_patrol_per_cell`, `max_total_per_cell`, and `beat_floors`.
4. **Audit Log Tampering or Truncation**: Silent edits to historical dispatch records.
   - Mitigation: Append-only JSONL with SHA-256 hash chaining (`prev_hash` -> `entry_hash`) and `HashChainedAuditLog.verify()`.
5. **CI Wheel / Import Drift**: Mismatches between macOS local runs and `ubuntu-latest` Python 3.11.
   - Mitigation: Pinned `pyproject.toml` dependencies, editable install, and `pytest -v`.
