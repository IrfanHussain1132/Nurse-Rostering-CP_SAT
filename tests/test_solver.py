"""Unit tests for CP-SAT solver and schedule feasibility (TEST 8)."""
import os
import sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.data_loader import load_problem
from core.solver import solve_roster
from core.validator import validate_schedule


def test_8_generated_schedule_is_feasible():
    """TEST 8: Generated schedule is feasible (total hard violations == 0)."""
    for scenario in ["Normal", "Low", "High"]:
        problem = load_problem(scenario=scenario, num_days=14)
        result = solve_roster(problem, time_limit=25.0)

        assert result.is_feasible, f"Solver failed for scenario {scenario} with status {result.status}"
        assert result.schedule is not None, f"Schedule is None for scenario {scenario}"
        assert result.status in ["OPTIMAL", "FEASIBLE"]

        # Rigorous validator check
        val = validate_schedule(problem, result.schedule)
        assert val["feasible"] is True, f"Validation returned infeasible for {scenario}: {val['violations']}"
        assert val["total_violations"] == 0, f"Violations found: {val['violations']}"
