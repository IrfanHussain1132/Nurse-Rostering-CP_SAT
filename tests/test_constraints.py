"""Unit tests for Hard Constraints (TEST 1 - TEST 7)."""
import os
import sys
import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import OFF, MORNING, EVENING, NIGHT, FORBIDDEN_TRANSITIONS
from core.data_loader import load_problem
from core.solver import solve_roster
from core.validator import validate_schedule


@pytest.fixture(scope="module")
def base_solution():
    """Generates a standard 14-day schedule once for constraint tests."""
    problem = load_problem(scenario="Normal", num_days=14)
    result = solve_roster(problem, time_limit=25.0)
    assert result.is_feasible, "Solver failed to find a feasible solution for Normal scenario!"
    return problem, result.schedule


def test_1_one_shift_per_nurse_per_day(base_solution):
    """TEST 1: No nurse works more than one shift per day."""
    problem, schedule = base_solution
    N, D = schedule.shape
    for n in range(N):
        for d in range(D):
            val = schedule[n, d]
            assert val in [OFF, MORNING, EVENING, NIGHT], f"Invalid shift value {val} at ({n}, {d})"

    # Validator check
    val_res = validate_schedule(problem, schedule)
    assert val_res["violations"]["one_shift_per_day"] == 0


def test_2_unavailable_nurse_never_assigned(base_solution):
    """TEST 2: Unavailable nurse is never assigned."""
    problem, schedule = base_solution
    N, D = schedule.shape
    for n in range(N):
        for d in range(D):
            if not problem.avail[n, d]:
                assert schedule[n, d] == OFF, f"Nurse {n} assigned on day {d} despite being on leave/unavailable!"

    val_res = validate_schedule(problem, schedule)
    assert val_res["violations"]["availability"] == 0


def test_3_coverage_requirement_satisfied(base_solution):
    """TEST 3: Coverage requirement is satisfied for all days and shifts."""
    problem, schedule = base_solution
    D = schedule.shape[1]
    for d in range(problem.start_day, D):
        for s in [MORNING, EVENING, NIGHT]:
            req = int(problem.demand[d, s])
            assigned = int(np.sum(schedule[:, d] == s))
            assert assigned >= req, f"Understaffing on day {d}, shift {s}: required {req}, got {assigned}"

    val_res = validate_schedule(problem, schedule)
    assert val_res["violations"]["coverage"] == 0


def test_4_skill_requirement_satisfied(base_solution):
    """TEST 4: Skill requirement (ICU-skilled nurses) is satisfied."""
    problem, schedule = base_solution
    D = schedule.shape[1]
    for d in range(problem.start_day, D):
        for s in [MORNING, EVENING, NIGHT]:
            s_req = int(problem.skill_req[d, s])
            if s_req > 0:
                skilled_assigned = int(np.sum((schedule[:, d] == s) & problem.skilled))
                assert skilled_assigned >= s_req, f"Skill shortage on day {d}, shift {s}: needed {s_req}, got {skilled_assigned}"

    val_res = validate_schedule(problem, schedule)
    assert val_res["violations"]["skill_requirements"] == 0


def test_5_rest_forbidden_transitions(base_solution):
    """TEST 5: Night -> Morning (and other forbidden transitions) do not occur."""
    problem, schedule = base_solution
    N, D = schedule.shape
    for n in range(N):
        for d in range(D - 1):
            s1 = schedule[n, d]
            s2 = schedule[n, d + 1]
            assert (s1, s2) not in FORBIDDEN_TRANSITIONS, (
                f"Nurse {n} has forbidden rest transition ({s1} -> {s2}) from day {d} to {d+1}"
            )

    val_res = validate_schedule(problem, schedule)
    assert val_res["violations"]["rest"] == 0


def test_6_maximum_consecutive_days(base_solution):
    """TEST 6: Maximum consecutive working days is respected."""
    problem, schedule = base_solution
    N, D = schedule.shape
    worked = (schedule >= 0)
    for n in range(N):
        max_consec = int(problem.max_consecutive_days[n])
        consec = 0
        for d in range(D):
            if worked[n, d]:
                consec += 1
                assert consec <= max_consec, f"Nurse {n} exceeded max consecutive days ({consec} > {max_consec}) ending on day {d}"
            else:
                consec = 0

    val_res = validate_schedule(problem, schedule)
    assert val_res["violations"]["consecutive_days"] == 0


def test_7_weekly_work_limit(base_solution):
    """TEST 7: Weekly work limit is respected in every 7-day rolling window."""
    problem, schedule = base_solution
    N, D = schedule.shape
    worked = (schedule >= 0)
    for n in range(N):
        max_weekly = int(problem.max_weekly_shifts[n])
        for d in range(D - 7 + 1):
            shifts_in_week = int(np.sum(worked[n, d:d + 7]))
            assert shifts_in_week <= max_weekly, (
                f"Nurse {n} worked {shifts_in_week} shifts in 7-day window [{d}..{d+6}], limit is {max_weekly}"
            )

    val_res = validate_schedule(problem, schedule)
    assert val_res["violations"]["weekly_limits"] == 0
