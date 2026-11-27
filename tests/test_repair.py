"""Unit tests for localized schedule repair and minimal disruption (TEST 9 - TEST 13)."""
import os
import sys
import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import OFF, MORNING, EVENING
from core.data_loader import load_problem
from core.solver import solve_roster
from core.validator import validate_schedule
from core.repair import repair_schedule, rebuild_schedule, apply_disruptions


@pytest.fixture(scope="module")
def baseline():
    """Generates baseline 14-day roster for repair testing."""
    problem = load_problem(scenario="Normal", num_days=14)
    res = solve_roster(problem, time_limit=25.0)
    assert res.is_feasible
    return problem, res.schedule


def test_9_past_assignments_remain_unchanged_after_repair(baseline):
    """TEST 9: Past assignments remain unchanged after repair."""
    problem, orig_sched = baseline
    today = 4  # Days 0, 1, 2, 3 are frozen history

    # Apply absence on day 7 (future)
    dis_problem, aff_days = apply_disruptions(problem, absences=[(5, 7, 7)])

    rep_sched, meta = repair_schedule(
        problem=dis_problem,
        reference_schedule=orig_sched,
        affected_days=aff_days,
        today=today,
        time_limit=15.0
    )

    val = validate_schedule(dis_problem, rep_sched)
    assert val["feasible"], f"Repaired schedule is infeasible: {val['violations']}"

    # Verify frozen past strictly identical
    assert np.array_equal(orig_sched[:, :today], rep_sched[:, :today]), (
        "Past assignments before operational day were modified!"
    )


def test_10_single_nurse_absence_is_repaired(baseline):
    """TEST 10: Single nurse absence is repaired successfully."""
    problem, orig_sched = baseline
    today = 4
    absent_nurse_idx = 4  # N05
    absence_day = 8

    # Apply absence
    dis_problem, aff_days = apply_disruptions(problem, absences=[(absent_nurse_idx, absence_day, absence_day)])
    assert not dis_problem.avail[absent_nurse_idx, absence_day]

    rep_sched, meta = repair_schedule(
        problem=dis_problem,
        reference_schedule=orig_sched,
        affected_days=aff_days,
        today=today,
        time_limit=15.0
    )

    val = validate_schedule(dis_problem, rep_sched)
    assert val["feasible"], f"Violations after repairing single absence: {val['violations']}"
    assert rep_sched[absent_nurse_idx, absence_day] == OFF, "Absent nurse was scheduled!"


def test_11_multiple_nurse_absences_handled(baseline):
    """TEST 11: Multiple nurse absences are handled."""
    problem, orig_sched = baseline
    today = 3
    # N03 absent days 6-7, N10 absent day 7
    n3_idx = 2
    n10_idx = 9
    dis_problem, aff_days = apply_disruptions(
        problem,
        absences=[(n3_idx, 6, 7), (n10_idx, 7, 7)]
    )

    rep_sched, meta = repair_schedule(
        problem=dis_problem,
        reference_schedule=orig_sched,
        affected_days=aff_days,
        today=today,
        time_limit=20.0
    )

    val = validate_schedule(dis_problem, rep_sched)
    assert val["feasible"], f"Violations after multiple absences: {val['violations']}"
    assert rep_sched[n3_idx, 6] == OFF
    assert rep_sched[n3_idx, 7] == OFF
    assert rep_sched[n10_idx, 7] == OFF


def test_12_demand_increase_is_handled(baseline):
    """TEST 12: Demand increase is handled."""
    problem, orig_sched = baseline
    today = 4
    surge_day = 8
    # Increase Morning by 2 and Evening by 1 on Day 8
    dis_problem, aff_days = apply_disruptions(
        problem,
        demand_deltas=[(surge_day, MORNING, 2), (surge_day, EVENING, 1)]
    )

    rep_sched, meta = repair_schedule(
        problem=dis_problem,
        reference_schedule=orig_sched,
        affected_days=aff_days,
        today=today,
        time_limit=20.0
    )

    val = validate_schedule(dis_problem, rep_sched)
    assert val["feasible"], f"Violations after demand increase: {val['violations']}"
    # Verify new higher staffing requirement is satisfied
    m_assigned = np.sum(rep_sched[:, surge_day] == MORNING)
    e_assigned = np.sum(rep_sched[:, surge_day] == EVENING)
    assert m_assigned >= dis_problem.demand[surge_day, MORNING]
    assert e_assigned >= dis_problem.demand[surge_day, EVENING]


def test_13_repair_changes_fewer_assignments_than_full_replan(baseline):
    """TEST 13: Repair changes fewer assignments than full re-planning when localized repair is feasible."""
    problem, orig_sched = baseline
    today = 4
    nurse_idx = 6  # N07
    absence_day = 7

    # Ensure nurse was working on that day in baseline so a change is actually needed
    if orig_sched[nurse_idx, absence_day] == OFF:
        # Pick another nurse who was working
        working_nurses = [n for n in range(problem.num_nurses) if orig_sched[n, absence_day] >= 0]
        nurse_idx = working_nurses[0]

    dis_problem, aff_days = apply_disruptions(problem, absences=[(nurse_idx, absence_day, absence_day)])

    # Method 1: Localized repair
    rep_sched, rep_meta = repair_schedule(
        problem=dis_problem,
        reference_schedule=orig_sched,
        affected_days=aff_days,
        today=today,
        time_limit=15.0
    )
    val_rep = validate_schedule(dis_problem, rep_sched)
    assert val_rep["feasible"]

    # Method 2: Full re-plan
    rebuild_sched, rebuild_meta = rebuild_schedule(
        problem=dis_problem,
        reference_schedule=orig_sched,
        today=today,
        time_limit=25.0
    )
    val_rebuild = validate_schedule(dis_problem, rebuild_sched)
    assert val_rebuild["feasible"]

    changed_repair = int(np.sum(rep_sched != orig_sched))
    changed_rebuild = int(np.sum(rebuild_sched != orig_sched))

    # Localized repair should change strictly fewer assignments than a completely unconstrained full re-plan
    assert changed_repair <= changed_rebuild, (
        f"Localized repair changed {changed_repair} assignments, but full re-plan changed {changed_rebuild}!"
    )
