from __future__ import annotations

import pytest

from replay.harness import DeterministicReplayHarness, ReplayConfig, SignalEvent
from src.dispatch.cpsat_optimizer import (
    CellDemand,
    OptimizerConstraints,
    UnitType,
    solve_dispatch_cpsat,
)


def _base_events() -> list[SignalEvent]:
    return [
        SignalEvent(1000, "cell_a", "venue_egress", 40.0, {}),
        SignalEvent(1050, "cell_a", "transit", 30.0, {"delayed_by_sec": 300}),
        SignalEvent(1100, "cell_b", "call_311", 10.0, {}),
        SignalEvent(1120, "cell_c", "call_311", 25.0, {}),
    ]


def test_deterministic_replay_fingerprint_matches_across_order_and_detects_delta() -> None:
    cfg = ReplayConfig(
        seed=7,
        transit_delay_sec=240,
        dropout_cells={"cell_b"},
        dropout_sources={"call_311"},
        storm_cell="cell_c",
        storm_window=(1000, 1200),
        storm_multiplier=3.0,
    )
    h1 = DeterministicReplayHarness(_base_events(), cfg)
    h2 = DeterministicReplayHarness(list(reversed(_base_events())), cfg)
    s1, s2 = h1.build_stream(), h2.build_stream()
    assert h1.fingerprint(s1) == h2.fingerprint(s2)

    cfg_diff = ReplayConfig(
        seed=7,
        transit_delay_sec=240,
        dropout_cells={"cell_b"},
        dropout_sources={"call_311"},
        storm_cell="cell_c",
        storm_window=(1000, 1200),
        storm_multiplier=1.5,
    )
    s3 = DeterministicReplayHarness(_base_events(), cfg_diff).build_stream()
    assert h1.fingerprint(s1) != h2.fingerprint(s3)


def test_infeasible_beat_floor_raises_value_error() -> None:
    cells = [
        CellDemand("cell_n", "beat-north", 0.8, True, True, False, 5),
        CellDemand("cell_s", "beat-south", 0.3, False, True, False, 5),
    ]
    constraints = OptimizerConstraints(
        beat_floors={"beat-north": 2, "beat-south": 2},
        max_patrol_per_cell=2,
        max_total_per_cell=4,
        require_crisis_eligibility=True,
    )
    with pytest.raises(ValueError, match="infeasible|unsolved"):
        solve_dispatch_cpsat(
            cells,
            available_units={UnitType.PATROL: 2, UnitType.TRAFFIC: 0, UnitType.CRISIS_CO_DISPATCH: 0},
            constraints=constraints,
        )


def test_weapons_flag_blocks_crisis_co_dispatch() -> None:
    cells = [
        CellDemand("cell_armed", "beat-west", 0.95, False, True, True, 2),
        CellDemand("cell_clear", "beat-east", 0.50, False, True, False, 4),
    ]
    constraints = OptimizerConstraints(
        beat_floors={},
        max_patrol_per_cell=3,
        max_total_per_cell=5,
        require_crisis_eligibility=True,
    )
    assignments = solve_dispatch_cpsat(
        cells,
        available_units={UnitType.PATROL: 1, UnitType.TRAFFIC: 0, UnitType.CRISIS_CO_DISPATCH: 2},
        constraints=constraints,
    )
    crisis_cells = {a.h3_cell for a in assignments if a.unit_type == UnitType.CRISIS_CO_DISPATCH}
    assert "cell_armed" not in crisis_cells


def test_anti_stacking_caps_enforced_for_patrol_and_total() -> None:
    cells = [
        CellDemand("cell_hot", "beat-core", 0.99, True, True, False, 1),
        CellDemand("cell_alt", "beat-edge", 0.20, False, True, False, 6),
    ]
    constraints = OptimizerConstraints(
        beat_floors={"beat-core": 1, "beat-edge": 1},
        max_patrol_per_cell=1,
        max_total_per_cell=2,
        require_crisis_eligibility=True,
    )
    assignments = solve_dispatch_cpsat(
        cells,
        available_units={UnitType.PATROL: 4, UnitType.TRAFFIC: 2, UnitType.CRISIS_CO_DISPATCH: 1},
        constraints=constraints,
    )
    patrol_by_cell: dict[str, int] = {}
    total_by_cell: dict[str, int] = {}
    for a in assignments:
        total_by_cell[a.h3_cell] = total_by_cell.get(a.h3_cell, 0) + a.count
        if a.unit_type == UnitType.PATROL:
            patrol_by_cell[a.h3_cell] = patrol_by_cell.get(a.h3_cell, 0) + a.count

    assert all(v <= 1 for v in patrol_by_cell.values())
    assert all(v <= 2 for v in total_by_cell.values())
