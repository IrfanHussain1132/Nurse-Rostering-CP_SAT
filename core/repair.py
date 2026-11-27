"""Localized schedule repair engine using CP-SAT with minimal disruption and window expansion."""
import time
from typing import List, Tuple, Dict, Any, Optional
import numpy as np

from config import (
    OFF, REPAIR_INITIAL_MARGIN, REPAIR_MAX_MARGIN,
    REPAIR_TIME_LIMIT_SECONDS, SOLVER_NUM_WORKERS
)
from .data_loader import RosteringProblem
from .solver import solve_roster, CPSATSolverResult
from .validator import validate_schedule
from .metrics import calculate_disruption, calculate_metrics


def apply_disruptions(
    problem: RosteringProblem,
    absences: Optional[List[Tuple[int, int, int]]] = None,
    demand_deltas: Optional[List[Tuple[int, int, int]]] = None
) -> Tuple[RosteringProblem, List[int]]:
    """Applies absences and/or demand changes to a copy of the problem.

    Args:
        problem: Base problem instance.
        absences: List of (nurse_idx, start_day, end_day) tuples.
        demand_deltas: List of (day, shift, additional_staff) tuples.

    Returns:
        Tuple: (modified_problem, list_of_affected_days)
    """
    P = problem.copy()
    affected_days_set = set()

    # Apply nurse absences
    if absences:
        for n_idx, s_day, e_day in absences:
            for d in range(max(0, s_day), min(P.num_days, e_day + 1)):
                P.avail[n_idx, d] = False
                affected_days_set.add(d)

    # Apply demand surge/changes
    if demand_deltas:
        for d, s, delta in demand_deltas:
            if 0 <= d < P.num_days:
                P.demand[d, s] = max(0, P.demand[d, s] + delta)
                affected_days_set.add(d)

    affected_days = sorted(list(affected_days_set))
    return P, affected_days


def repair_schedule(
    problem: RosteringProblem,
    reference_schedule: np.ndarray,
    affected_days: List[int],
    today: int,
    initial_margin: int = REPAIR_INITIAL_MARGIN,
    max_margin: int = REPAIR_MAX_MARGIN,
    time_limit: float = REPAIR_TIME_LIMIT_SECONDS
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Performs localized CP-SAT repair on an existing schedule.

    Strategy:
    1. Freeze all days strictly before `today` (hard constraint).
    2. Start with a localized window: [min(affected) - margin, max(affected) + margin].
    3. Freeze all assignments outside this window.
    4. Solve with disruption penalties against reference_schedule.
    5. Validate hard constraints. If infeasible, expand margin and retry.
    6. Escalate to full re-plan of future days (today..D) only if localized windows fail.

    Returns:
        Tuple: (repaired_schedule, metadata_dict)
    """
    start_time = time.time()
    N = problem.num_nurses
    D = problem.num_days

    # If no affected days or disruption doesn't affect active assignments, quick return
    if not affected_days:
        return reference_schedule.copy(), {
            "strategy": "none_needed",
            "time": 0.0,
            "margin_used": 0,
            "attempts": 0,
            "status": "OPTIMAL",
            "fallback_used": False
        }

    d_min_affected = min(affected_days)
    d_max_affected = max(affected_days)

    attempts = 0
    margin = initial_margin
    best_result = None

    while margin <= max_margin:
        attempts += 1
        win_start = max(today, d_min_affected - margin)
        win_end = min(D - 1, d_max_affected + margin)

        # Build frozen mask: True means frozen (cannot change)
        frozen_mask = np.zeros((N, D), dtype=bool)
        # All days < today are frozen
        frozen_mask[:, :today] = True
        # All days before win_start or after win_end are frozen
        frozen_mask[:, :win_start] = True
        frozen_mask[:, win_end + 1:] = True

        # Unfreeze any nurse specifically unavailable so the solver sets them to OFF
        for n in range(N):
            for d in range(D):
                if not problem.avail[n, d]:
                    frozen_mask[n, d] = False

        res = solve_roster(
            problem=problem,
            reference_schedule=reference_schedule,
            frozen_days_limit=today,
            frozen_mask=frozen_mask,
            time_limit=time_limit,
            num_workers=SOLVER_NUM_WORKERS
        )

        if res.is_feasible and res.schedule is not None:
            # Validate strict hard constraints
            val = validate_schedule(problem, res.schedule)
            if val["feasible"]:
                elapsed = time.time() - start_time
                changed, pct = calculate_disruption(reference_schedule, res.schedule)
                return res.schedule, {
                    "strategy": f"localized_margin_{margin}",
                    "time": round(elapsed, 3),
                    "margin_used": margin,
                    "window": (win_start, win_end),
                    "attempts": attempts,
                    "status": res.status,
                    "changed_assignments": changed,
                    "disruption_pct": round(pct, 2),
                    "fallback_used": False
                }

        # Expand repair window
        margin += 1

    # Fallback: full re-plan from `today` onwards
    replan_res = rebuild_schedule(
        problem=problem,
        reference_schedule=reference_schedule,
        today=today,
        time_limit=time_limit * 1.5
    )
    replan_schedule, replan_meta = replan_res
    replan_meta["fallback_used"] = True
    replan_meta["attempts"] = attempts + 1
    return replan_schedule, replan_meta


def rebuild_schedule(
    problem: RosteringProblem,
    reference_schedule: np.ndarray,
    today: int,
    time_limit: float = REPAIR_TIME_LIMIT_SECONDS * 2
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Performs a full re-plan from `today` onwards (Static CP-SAT baseline).

    Freezes days strictly < today, but allows complete re-optimization of all days >= today.
    """
    start_time = time.time()
    res = solve_roster(
        problem=problem,
        reference_schedule=reference_schedule,
        frozen_days_limit=today,
        frozen_mask=None,
        time_limit=time_limit,
        num_workers=SOLVER_NUM_WORKERS
    )
    elapsed = time.time() - start_time

    if res.is_feasible and res.schedule is not None:
        changed, pct = calculate_disruption(reference_schedule, res.schedule)
        return res.schedule, {
            "strategy": "full_replan",
            "time": round(elapsed, 3),
            "margin_used": "all_future",
            "status": res.status,
            "changed_assignments": changed,
            "disruption_pct": round(pct, 2)
        }

    return reference_schedule.copy(), {
        "strategy": "replan_failed",
        "time": round(elapsed, 3),
        "status": "INFEASIBLE",
        "changed_assignments": 0,
        "disruption_pct": 0.0
    }
