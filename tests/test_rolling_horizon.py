"""Unit tests for rolling horizon scheduling execution."""
import os
import sys
import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.data_loader import load_problem
from core.rolling_horizon import RollingHorizonManager
from core.validator import validate_schedule


def test_rolling_horizon_lifecycle():
    """Verify observe -> optimize -> execute -> update -> advance lifecycle."""
    problem = load_problem(scenario="Normal", num_days=14)
    rhm = RollingHorizonManager(problem, horizon_length=14)

    # 1. Initial Optimization
    init_res = rhm.generate_initial_roster(time_limit=20.0)
    assert init_res.is_feasible
    initial_schedule = rhm.schedule.copy()
    assert validate_schedule(rhm.problem, initial_schedule)["feasible"]

    # 2. Advance horizon by 3 days (Days 0, 1, 2 committed)
    adv_res = rhm.advance_horizon(days_executed=3)
    assert adv_res.is_feasible
    advanced_schedule = rhm.schedule

    # Days 0, 1, 2 must remain identical to initial schedule
    assert np.array_equal(initial_schedule[:, :3], advanced_schedule[:, :3])
    assert validate_schedule(rhm.problem, advanced_schedule)["feasible"]

    # 3. Handle disruption in advanced horizon (e.g. Day 6 nurse absence)
    repaired_sched, meta = rhm.handle_disruption(absences=[(1, 6, 6)])
    assert validate_schedule(rhm.problem, repaired_sched)["feasible"]
    assert np.array_equal(initial_schedule[:, :3], repaired_sched[:, :3])
