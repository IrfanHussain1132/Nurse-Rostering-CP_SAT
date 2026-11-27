"""Hard constraints implementation for CP-SAT nurse rostering."""
from typing import Dict, Any, Optional
import numpy as np
from ortools.sat.python import cp_model

from config import (
    OFF, MORNING, EVENING, NIGHT, N_SHIFTS, FORBIDDEN_TRANSITIONS,
    DEFAULT_MAX_CONSECUTIVE_DAYS, DEFAULT_MAX_WEEKLY_SHIFTS
)
from .data_loader import RosteringProblem


def add_hard_constraints(
    model: cp_model.CpModel,
    problem: RosteringProblem,
    x: Dict[tuple, cp_model.IntVar],
    w: Dict[tuple, cp_model.IntVar],
    frozen_schedule: Optional[np.ndarray] = None,
    frozen_days_limit: int = 0,
    frozen_mask: Optional[np.ndarray] = None
) -> None:
    """Adds all 8 mandatory Hard Constraints to the CP-SAT model.

    Args:
        model: OR-Tools CpModel instance.
        problem: RosteringProblem containing dimensions, demand, availability, etc.
        x: Dict mapping (n, d, s) -> BoolVar.
        w: Dict mapping (n, d) -> BoolVar representing whether nurse n works day d.
        frozen_schedule: Array of shape (N, D) containing previous schedule (for repair/rolling).
        frozen_days_limit: Days before this threshold (d < frozen_days_limit) are strictly frozen.
        frozen_mask: Optional boolean matrix (N, D) where True means (n, d) must keep frozen_schedule.
    """
    N = problem.num_nurses
    D = problem.num_days

    # --------------------------------------------------------------------------
    # HARD CONSTRAINT 1: At most one shift per nurse per day
    # Link w[n, d] == sum(x[n, d, s])
    # --------------------------------------------------------------------------
    for n in range(N):
        for d in range(D):
            shifts_today = [x[n, d, s] for s in range(N_SHIFTS)]
            model.Add(sum(shifts_today) == w[n, d])
            model.Add(w[n, d] <= 1)

    # --------------------------------------------------------------------------
    # HARD CONSTRAINT 2: Staffing coverage per shift
    # For every day d >= start_day and shift s: sum_n x[n, d, s] >= demand[d, s]
    # --------------------------------------------------------------------------
    for d in range(problem.start_day, D):
        for s in range(N_SHIFTS):
            req = int(problem.demand[d, s])
            if req > 0:
                model.Add(sum(x[n, d, s] for n in range(N)) >= req)

    # --------------------------------------------------------------------------
    # HARD CONSTRAINT 3: Nurse availability & leave
    # If nurse n is not available on day d: x[n, d, s] == 0
    # --------------------------------------------------------------------------
    for n in range(N):
        for d in range(D):
            if not problem.avail[n, d]:
                model.Add(w[n, d] == 0)
                for s in range(N_SHIFTS):
                    model.Add(x[n, d, s] == 0)

    # --------------------------------------------------------------------------
    # HARD CONSTRAINT 4: Skill eligibility (ICU qualification)
    # At least skill_req[d, s] skilled nurses on each shift
    # --------------------------------------------------------------------------
    skilled_indices = [n for n in range(N) if problem.skilled[n]]
    for d in range(problem.start_day, D):
        for s in range(N_SHIFTS):
            s_req = int(problem.skill_req[d, s])
            if s_req > 0:
                model.Add(sum(x[n, d, s] for n in skilled_indices) >= s_req)

    # --------------------------------------------------------------------------
    # HARD CONSTRAINT 5: Mandatory rest between shifts (forbidden transitions)
    # Night -> Morning, Evening -> Morning, Night -> Evening
    # --------------------------------------------------------------------------
    for n in range(N):
        for d in range(D - 1):
            for s1, s2 in FORBIDDEN_TRANSITIONS:
                # x[n, d, s1] + x[n, d+1, s2] <= 1
                model.Add(x[n, d, s1] + x[n, d + 1, s2] <= 1)

    # --------------------------------------------------------------------------
    # HARD CONSTRAINT 6: Maximum consecutive working days
    # Sliding window of (max_consecutive_days + 1) days must have sum <= max_consec
    # --------------------------------------------------------------------------
    for n in range(N):
        max_consec = int(problem.max_consecutive_days[n]) if len(problem.max_consecutive_days) > n else DEFAULT_MAX_CONSECUTIVE_DAYS
        window_size = max_consec + 1
        for d in range(D - window_size + 1):
            model.Add(sum(w[n, d + k] for k in range(window_size)) <= max_consec)

    # --------------------------------------------------------------------------
    # HARD CONSTRAINT 7: Weekly working limit
    # Rolling 7-day period has sum <= max_weekly_shifts
    # --------------------------------------------------------------------------
    for n in range(N):
        max_weekly = int(problem.max_weekly_shifts[n]) if len(problem.max_weekly_shifts) > n else DEFAULT_MAX_WEEKLY_SHIFTS
        for d in range(D - 7 + 1):
            model.Add(sum(w[n, d + k] for k in range(7)) <= max_weekly)

    # --------------------------------------------------------------------------
    # HARD CONSTRAINT 8: Past assignments frozen during repair / rolling horizon
    # --------------------------------------------------------------------------
    if frozen_schedule is not None:
        for n in range(N):
            for d in range(D):
                # Check if day is past or specifically masked to stay frozen
                is_frozen_day = (d < frozen_days_limit)
                is_masked_frozen = (frozen_mask is not None and frozen_mask[n, d])
                
                if is_frozen_day or is_masked_frozen:
                    old_val = int(frozen_schedule[n, d])
                    if old_val == OFF:
                        model.Add(w[n, d] == 0)
                        for s in range(N_SHIFTS):
                            model.Add(x[n, d, s] == 0)
                    else:
                        model.Add(w[n, d] == 1)
                        for s in range(N_SHIFTS):
                            if s == old_val:
                                model.Add(x[n, d, s] == 1)
                            else:
                                model.Add(x[n, d, s] == 0)
