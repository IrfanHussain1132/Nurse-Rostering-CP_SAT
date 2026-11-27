"""Unit tests for fairness metrics and Jain index calculations (TEST 14)."""
import os
import sys
import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.metrics import (
    jain_fairness_index,
    calculate_workload_stats,
    calculate_coverage,
    calculate_metrics
)
from core.data_loader import load_problem
from core.solver import solve_roster


def test_14_jain_fairness_mathematical_properties():
    """TEST 14: Fairness metrics are calculated correctly."""
    # 1. Perfect equality: all nurses have identical shifts
    equal_loads = np.array([6, 6, 6, 6, 6])
    assert pytest.approx(jain_fairness_index(equal_loads), 1e-5) == 1.0

    # 2. Maximum inequality: 1 nurse works all, others 0
    unequal_loads = np.array([20, 0, 0, 0])
    # J = 20^2 / (4 * 400) = 400 / 1600 = 0.25
    assert pytest.approx(jain_fairness_index(unequal_loads), 1e-5) == 0.25

    # 3. Intermediate distribution
    mid_loads = np.array([5, 6, 5, 6, 5, 6])
    j_mid = jain_fairness_index(mid_loads)
    assert 0.98 <= j_mid <= 1.0

    # 4. Empty and zero arrays
    assert jain_fairness_index(np.array([])) == 1.0
    assert jain_fairness_index(np.array([0, 0, 0])) == 1.0


def test_14_comprehensive_metrics_integration():
    """Verify metrics calculation on actual CP-SAT generated roster."""
    problem = load_problem(scenario="Normal", num_days=14)
    result = solve_roster(problem, time_limit=25.0)
    assert result.is_feasible

    metrics = calculate_metrics(problem, result.schedule, solver_time=result.solve_time)

    assert metrics["coverage_pct"] >= 99.9
    assert metrics["jain_fairness_index"] >= 0.85, f"Jain index too low: {metrics['jain_fairness_index']}"
    assert metrics["std_total_shifts"] >= 0.0
    assert metrics["std_night_shifts"] >= 0.0
    assert metrics["std_weekend_shifts"] >= 0.0
    assert metrics["hard_violations"] == 0
