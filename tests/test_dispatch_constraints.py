import pytest
from src.dispatch.cpsat_optimizer import CellDemand, OptimizerConstraints, UnitType, solve_dispatch_cpsat

def test_weapons_flag_blocks_crisis_co_dispatch():
    cells = [CellDemand("c1", "b1", 0.9, False, True, weapons_flag=True, travel_time_min=2)]
    out = solve_dispatch_cpsat(cells, {UnitType.CRISIS_CO_DISPATCH: 2, UnitType.PATROL: 2}, OptimizerConstraints({"b1": 1}, max_patrol_per_cell=2, max_total_per_cell=4))
    assert all(a.unit_type != UnitType.CRISIS_CO_DISPATCH for a in out)

def test_anti_stacking_cap_enforced():
    cells = [CellDemand("c1", "b1", 0.95, True, True, travel_time_min=1), CellDemand("c2", "b2", 0.2, False, True, travel_time_min=5)]
    out = solve_dispatch_cpsat(cells, {UnitType.PATROL: 5}, OptimizerConstraints({"b1": 1, "b2": 1}, max_patrol_per_cell=2, max_total_per_cell=4))
    c1_patrol = sum(a.count for a in out if a.h3_cell == "c1" and a.unit_type == UnitType.PATROL)
    assert c1_patrol <= 2

def test_infeasible_beat_floor_raises():
    cells = [CellDemand("c1", "b1", 0.5, False, True)]
    with pytest.raises(ValueError):
        solve_dispatch_cpsat(cells, {UnitType.PATROL: 1}, OptimizerConstraints({"b1": 5}))
