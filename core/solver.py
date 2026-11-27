"""Solver module: runs Google OR-Tools CP-SAT and extracts solutions."""
import time
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, Tuple
import numpy as np
from ortools.sat.python import cp_model

from config import (
    OFF, MORNING, EVENING, NIGHT, N_SHIFTS,
    SOLVER_TIME_LIMIT_SECONDS, SOLVER_NUM_WORKERS
)
from .data_loader import RosteringProblem
from .cpsat_model import build_cpsat_model


@dataclass
class CPSATSolverResult:
    schedule: Optional[np.ndarray]     # (N, D) integer array: -1 for OFF, 0=M, 1=E, 2=N
    status: str                        # "OPTIMAL", "FEASIBLE", "INFEASIBLE", "UNKNOWN"
    is_feasible: bool
    objective_value: float
    best_objective_bound: float
    solve_time: float
    status_code: int
    info: Dict[str, Any] = field(default_factory=dict)


def solve_roster(
    problem: RosteringProblem,
    reference_schedule: Optional[np.ndarray] = None,
    frozen_days_limit: int = 0,
    frozen_mask: Optional[np.ndarray] = None,
    time_limit: float = SOLVER_TIME_LIMIT_SECONDS,
    num_workers: int = SOLVER_NUM_WORKERS,
    log_search_progress: bool = False
) -> CPSATSolverResult:
    """Builds and solves the CP-SAT nurse rostering model.

    Args:
        problem: RosteringProblem definition.
        reference_schedule: Previous schedule if in repair mode.
        frozen_days_limit: Freeze days before this day index.
        frozen_mask: Boolean mask of frozen (nurse, day) cells.
        time_limit: Max execution time in seconds.
        num_workers: Number of CPU search workers.
        log_search_progress: Print CP-SAT search logs.

    Returns:
        CPSATSolverResult with status, schedule matrix, and solver metrics.
    """
    start_time = time.time()
    
    # 1. Build Model
    model, x_vars, w_vars, telemetry = build_cpsat_model(
        problem=problem,
        reference_schedule=reference_schedule,
        frozen_days_limit=frozen_days_limit,
        frozen_mask=frozen_mask
    )

    # 2. Configure Solver
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = float(time_limit)
    solver.parameters.num_search_workers = int(num_workers)
    solver.parameters.log_search_progress = bool(log_search_progress)

    # 3. Solve Model
    status_code = solver.Solve(model)
    elapsed_time = time.time() - start_time

    # 4. Map Status
    status_map = {
        cp_model.OPTIMAL: "OPTIMAL",
        cp_model.FEASIBLE: "FEASIBLE",
        cp_model.INFEASIBLE: "INFEASIBLE",
        cp_model.MODEL_INVALID: "MODEL_INVALID",
        cp_model.UNKNOWN: "UNKNOWN"
    }
    status_str = status_map.get(status_code, "UNKNOWN")
    is_feasible = status_code in [cp_model.OPTIMAL, cp_model.FEASIBLE]

    schedule = None
    obj_val = float("inf")
    best_bound = 0.0

    if is_feasible:
        obj_val = float(solver.ObjectiveValue())
        best_bound = float(solver.BestObjectiveBound())
        schedule = np.full((problem.num_nurses, problem.num_days), OFF, dtype=int)

        for n in range(problem.num_nurses):
            for d in range(problem.num_days):
                for s in range(N_SHIFTS):
                    if solver.Value(x_vars[n, d, s]) == 1:
                        schedule[n, d] = s
                        break

    return CPSATSolverResult(
        schedule=schedule,
        status=status_str,
        is_feasible=is_feasible,
        objective_value=obj_val if is_feasible else -1.0,
        best_objective_bound=best_bound if is_feasible else -1.0,
        solve_time=elapsed_time,
        status_code=status_code,
        info={
            "wall_time": float(solver.WallTime()),
            "user_time": float(solver.UserTime()),
            "deterministic_time": float(solver.deterministic_time),
            "num_branches": int(solver.NumBranches()),
            "num_conflicts": int(solver.NumConflicts()),
            "scenario": problem.scenario_name
        }
    )
