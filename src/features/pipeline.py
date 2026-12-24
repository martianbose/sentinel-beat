from dataclasses import dataclass
from typing import Iterable

@dataclass(frozen=True)
class EventRecord:
    ts: int
    h3_cell: str
    beat: str
    source: str
    value: float
    crisis_eligible: bool = True
    weapons_flag: bool = False
    meta: dict | None = None

@dataclass(frozen=True)
class CellFeatureVector:
    h3_cell: str
    beat: str
    egress_surge: bool
    crisis_eligible: bool
    weapons_flag: bool
    stale_feed: bool
    dropout_imputed: bool
    storm_flagged: bool
    escalation_score: float
    shap_contributions: dict[str, float]

def build_cell_features(events: Iterable[EventRecord], reference_ts: int, expected_cells_by_beat: dict[str, list[tuple[str, bool, bool]]], stale_threshold_sec: int = 180) -> list[CellFeatureVector]:
    grouped: dict[str, list[EventRecord]] = {}
    for ev in events:
        grouped.setdefault(ev.h3_cell, []).append(ev)
    vectors: list[CellFeatureVector] = []
    for beat, cell_specs in expected_cells_by_beat.items():
        for h3_cell, crisis_eligible, weapons_flag in cell_specs:
            evs = grouped.get(h3_cell, [])
            meta_all = [e.meta or {} for e in evs]
            stale_feed = any(m.get("delayed_by_sec", 0) >= stale_threshold_sec or (reference_ts - e.ts) >= stale_threshold_sec for e, m in zip(evs, meta_all) if e.source == "transit")
            storm_flagged = any(bool(m.get("injected_storm", False)) for m in meta_all)
            dropout_imputed = "call_311" not in {e.source for e in evs} and len(cell_specs) > 0
            egress_raw = sum(e.value for e in evs if e.source == "venue_egress")
            transit_raw = sum(e.value for e in evs if e.source == "transit")
            calls_raw = sum(e.value for e in evs if e.source == "call_311")
            transit_weight = 0.35 if stale_feed else 1.0
            calls_weight = 0.25 if storm_flagged else 1.0
            shap_contributions = {"venue_egress": round(min(0.45, egress_raw * 0.01), 4), "transit_delay": round(min(0.35, transit_raw * 0.01 * transit_weight), 4), "call_311_cluster": round(min(0.30, calls_raw * 0.02 * calls_weight), 4), "stale_feed_discount": round(-0.12 if stale_feed else 0.0, 4), "storm_dampener": round(-0.15 if storm_flagged else 0.0, 4), "dropout_imputed": round(-0.10 if dropout_imputed else 0.0, 4)}
            escalation_score = max(0.0, min(1.0, round(sum(shap_contributions.values()), 4)))
            vectors.append(CellFeatureVector(h3_cell, beat, egress_raw >= 25.0, crisis_eligible, weapons_flag, stale_feed, dropout_imputed, storm_flagged, escalation_score, shap_contributions))
    return vectors
