# Threat Model & Abuse Mitigations
- **False-alarm storms / 311 spoofing:** Flagged via `storm_flagged` and attenuated in feature weights.
- **Stale or delayed transit feeds:** Flagged via `stale_feed` when delay exceeds `stale_threshold_sec`.
- **Sensor dropouts:** Tracked explicitly via `dropout_imputed` rather than silently zeroed.
- **Dispatch dogpiling / unsafe co-dispatch:** Prevented by anti-stacking caps, minimum beat floors, and weapons-flag eligibility blocks.
