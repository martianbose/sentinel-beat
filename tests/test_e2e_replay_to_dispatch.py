from replay.harness import DeterministicReplayHarness, ReplayConfig, SignalEvent
from src.dispatch.cpsat_optimizer import CellDemand, OptimizerConstraints, UnitType, solve_dispatch_cpsat
from src.features.pipeline import EventRecord, build_cell_features

def test_fault_injected_replay_flags_shap_and_cpsat_dispatch():
    base_events = [SignalEvent(ts=1000, h3_cell="cell_stadium", source="venue_egress", value=40.0), SignalEvent(ts=1010, h3_cell="cell_stadium", source="transit", value=30.0), SignalEvent(ts=1020, h3_cell="cell_stadium", source="call_311", value=12.0), SignalEvent(ts=1000, h3_cell="cell_quiet", source="call_311", value=2.0), SignalEvent(ts=1000, h3_cell="cell_weapons", source="call_311", value=20.0)]
    cfg = ReplayConfig(seed=42, transit_delay_sec=300, dropout_cells={"cell_quiet"}, dropout_sources={"call_311"}, storm_cell="cell_weapons", storm_multiplier=8.0, storm_window=(900, 1200))
    harness = DeterministicReplayHarness(base_events, cfg)
    stream_a, stream_b = harness.build_stream(), harness.build_stream()
    assert harness.fingerprint(stream_a) == harness.fingerprint(stream_b)
    beat_map = {"cell_stadium": ("beat-north", True, False, 4), "cell_quiet": ("beat-south", True, False, 6), "cell_weapons": ("beat-west", True, True, 5)}
    records = [EventRecord(ev.ts, ev.h3_cell, beat_map[ev.h3_cell][0], ev.source, ev.value, beat_map[ev.h3_cell][1], beat_map[ev.h3_cell][2], ev.meta) for ev in stream_a]
    features = build_cell_features(records, 1350, {"beat-north": [("cell_stadium", True, False)], "beat-south": [("cell_quiet", True, False)], "beat-west": [("cell_weapons", True, True)]}, 180)
    by_cell = {f.h3_cell: f for f in features}
    assert by_cell["cell_stadium"].stale_feed is True
    assert by_cell["cell_stadium"].shap_contributions["stale_feed_discount"] < 0
    assert by_cell["cell_quiet"].dropout_imputed is True
    assert by_cell["cell_weapons"].storm_flagged is True
    assert by_cell["cell_weapons"].shap_contributions["storm_dampener"] < 0
    demands = [CellDemand(f.h3_cell, f.beat, f.escalation_score, f.egress_surge, f.crisis_eligible, f.weapons_flag, beat_map[f.h3_cell][3]) for f in features]
    assignments = solve_dispatch_cpsat(demands, {UnitType.PATROL: 3, UnitType.TRAFFIC: 2, UnitType.CRISIS_CO_DISPATCH: 2}, OptimizerConstraints({"beat-north": 1, "beat-south": 1, "beat-west": 1}, 2, 4))
    beat_totals = {}
    for a in assignments:
        beat_totals[a.beat] = beat_totals.get(a.beat, 0) + a.count
    for beat, floor in {"beat-north": 1, "beat-south": 1, "beat-west": 1}.items():
        assert beat_totals.get(beat, 0) >= floor
    patrol_per_cell = {}
    for a in assignments:
        if a.unit_type == UnitType.PATROL:
            patrol_per_cell[a.h3_cell] = patrol_per_cell.get(a.h3_cell, 0) + a.count
        if a.unit_type == UnitType.CRISIS_CO_DISPATCH:
            assert a.h3_cell != "cell_weapons"
    assert all(cnt <= 2 for cnt in patrol_per_cell.values())
    assert any(a.h3_cell == "cell_stadium" and a.unit_type == UnitType.TRAFFIC for a in assignments)
