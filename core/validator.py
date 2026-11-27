"""Rigorous independent validation of hard constraints on generated schedules."""
from typing import Dict, Any
import numpy as np

from config import (
    OFF, MORNING, EVENING, NIGHT, N_SHIFTS, FORBIDDEN_TRANSITIONS,
    DEFAULT_MAX_CONSECUTIVE_DAYS, DEFAULT_MAX_WEEKLY_SHIFTS
)
from .data_loader import RosteringProblem


def validate_schedule(problem: RosteringProblem, schedule: np.ndarray) -> Dict[str, Any]:
    """Validates all hard constraints on a schedule matrix.

    Args:
        problem: RosteringProblem containing constraints and requirements.
        schedule: (N, D) integer array with shift assignments (-1, 0, 1, 2).

    Returns:
        Dict: {
            "feasible": bool (True only if total violations == 0),
            "total_violations": int,
            "violations": {
                "coverage": int,
                "skill_requirements": int,
                "availability": int,
                "rest": int,
                "consecutive_days": int,
                "weekly_limits": int,
                "one_shift_per_day": int
            }
        }
    """
    if schedule is None:
        return {
            "feasible": False,
            "total_violations": 9999,
            "violations": {"error": 9999}
        }

    N, D = schedule.shape
    worked = (schedule >= 0)
    v: Dict[str, int] = {}

    # 1. One shift per day (matrix shape guarantees 1 per cell; check valid codes)
    invalid_codes = int(np.sum(~np.isin(schedule, [OFF, MORNING, EVENING, NIGHT])))
    v["one_shift_per_day"] = invalid_codes

    # 2. Staffing coverage
    understaffed = 0
    for d in range(problem.start_day, D):
        for s in range(N_SHIFTS):
            req = int(problem.demand[d, s])
            assigned = int(np.sum(schedule[:, d] == s))
            if assigned < req:
                understaffed += (req - assigned)
    v["coverage"] = understaffed

    # 3. Skill requirements
    skill_short = 0
    for d in range(problem.start_day, D):
        for s in range(N_SHIFTS):
            s_req = int(problem.skill_req[d, s])
            if s_req > 0:
                skilled_assigned = int(np.sum((schedule[:, d] == s) & problem.skilled))
                if skilled_assigned < s_req:
                    skill_short += (s_req - skilled_assigned)
    v["skill_requirements"] = skill_short

    # 4. Nurse availability & leave
    unavail_worked = 0
    for n in range(N):
        for d in range(D):
            if not problem.avail[n, d] and worked[n, d]:
                unavail_worked += 1
    v["availability"] = unavail_worked

    # 5. Rest between shifts (forbidden transitions)
    rest_violations = 0
    for n in range(N):
        for d in range(D - 1):
            s1 = schedule[n, d]
            s2 = schedule[n, d + 1]
            if (s1, s2) in FORBIDDEN_TRANSITIONS:
                rest_violations += 1
    v["rest"] = rest_violations

    # 6. Maximum consecutive working days
    consec_violations = 0
    for n in range(N):
        max_consec = int(problem.max_consecutive_days[n]) if len(problem.max_consecutive_days) > n else DEFAULT_MAX_CONSECUTIVE_DAYS
        run = 0
        for d in range(D):
            if worked[n, d]:
                run += 1
                if run > max_consec:
                    consec_violations += 1
            else:
                run = 0
    v["consecutive_days"] = consec_violations

    # 7. Weekly work limit (rolling 7-day windows)
    weekly_violations = 0
    if D >= 7:
        for n in range(N):
            max_weekly = int(problem.max_weekly_shifts[n]) if len(problem.max_weekly_shifts) > n else DEFAULT_MAX_WEEKLY_SHIFTS
            for d in range(D - 7 + 1):
                shifts_in_week = int(np.sum(worked[n, d:d + 7]))
                if shifts_in_week > max_weekly:
                    weekly_violations += (shifts_in_week - max_weekly)
    v["weekly_limits"] = weekly_violations

    total_violations = sum(v.values())

    return {
        "feasible": total_violations == 0,
        "total_violations": total_violations,
        "violations": v
    }
