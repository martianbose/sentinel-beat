from dataclasses import dataclass
from enum import Enum
from ortools.sat.python import cp_model

class UnitType(str, Enum):
    PATROL = "patrol"
    TRAFFIC = "traffic"
    CRISIS_CO_DISPATCH = "crisis_co_dispatch"

@dataclass(frozen=True)
class CellDemand:
    h3_cell: str
    beat: str
    escalation_score: float
    egress_surge: bool
    crisis_eligible: bool
    weapons_flag: bool = False
    travel_time_min: int = 5

@dataclass(frozen=True)
class OptimizerConstraints:
    beat_floors: dict[str, int]
    max_patrol_per_cell: int = 2
    max_total_per_cell: int = 4
    require_crisis_eligibility: bool = True

@dataclass(frozen=True)
class DispatchAssignment:
    h3_cell: str
    beat: str
    unit_type: UnitType
    count: int

def solve_dispatch_cpsat(cells: list[CellDemand], available_units: dict[UnitType, int], constraints: OptimizerConstraints, time_limit_sec: float = 5.0) -> list[DispatchAssignment]:
    model = cp_model.CpModel()
    unit_types = list(UnitType)
    x = {}
    for cell in cells:
        for ut in unit_types:
            upper = available_units.get(ut, 0)
            if ut == UnitType.PATROL:
                upper = min(upper, constraints.max_patrol_per_cell)
            if ut == UnitType.CRISIS_CO_DISPATCH and constraints.require_crisis_eligibility and (not cell.crisis_eligible or cell.weapons_flag):
                upper = 0
            x[(cell.h3_cell, ut)] = model.NewIntVar(0, upper, f"x_{cell.h3_cell}_{ut.value}")
    for ut in unit_types:
        model.Add(sum(x[(cell.h3_cell, ut)] for cell in cells) <= available_units.get(ut, 0))
    for cell in cells:
        model.Add(sum(x[(cell.h3_cell, ut)] for ut in unit_types) <= constraints.max_total_per_cell)
    by_beat = {}
    for cell in cells:
        by_beat.setdefault(cell.beat, []).append(cell)
    for beat, floor in constraints.beat_floors.items():
        model.Add(sum(x[(c.h3_cell, ut)] for c in by_beat.get(beat, []) for ut in unit_types) >= floor)
    terms = []
    for cell in cells:
        score = int(round(cell.escalation_score * 1000))
        travel = cell.travel_time_min * 15
        egress = 400 if cell.egress_surge else 0
        terms.append((score - travel) * x[(cell.h3_cell, UnitType.PATROL)])
        terms.append((score + egress - travel) * x[(cell.h3_cell, UnitType.TRAFFIC)])
        crisis_w = (score + 250 - travel) if (cell.crisis_eligible and not cell.weapons_flag) else -100000
        terms.append(crisis_w * x[(cell.h3_cell, UnitType.CRISIS_CO_DISPATCH)])
    model.Maximize(sum(terms))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_sec
    solver.parameters.random_seed = 42
    status = solver.Solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise ValueError(f"CP-SAT dispatch infeasible or unsolved (status={status})")
    return [DispatchAssignment(cell.h3_cell, cell.beat, ut, int(solver.Value(x[(cell.h3_cell, ut)]))) for cell in cells for ut in unit_types if int(solver.Value(x[(cell.h3_cell, ut)])) > 0]
