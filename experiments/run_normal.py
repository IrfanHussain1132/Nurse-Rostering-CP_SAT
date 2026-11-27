"""Experiment A: Normal Demand baseline optimization using CP-SAT."""
import os
import sys
import json
import numpy as np

# Ensure project root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.data_loader import load_problem
from core.solver import solve_roster
from core.validator import validate_schedule
from core.metrics import calculate_metrics


def run_experiment_normal():
    print("=" * 70)
    print("EXPERIMENT A: Normal Demand Baseline (CP-SAT)")
    print("=" * 70)

    problem = load_problem(scenario="Normal", num_days=14)
    print(f"Problem: {problem.num_nurses} nurses, {problem.num_days} days, Scenario: {problem.scenario_name}")
    print(f"Total Required Shifts: {int(np.sum(problem.demand))}")

    result = solve_roster(problem=problem, time_limit=30.0, log_search_progress=False)
    print(f"Solver Status: {result.status}")
    print(f"Solver Time:   {result.solve_time:.3f} s")
    print(f"Objective Val: {result.objective_value:.2f}")

    if not result.is_feasible:
        print("ERROR: Solver could not find a feasible schedule!")
        return None

    # Strict independent validation
    val = validate_schedule(problem, result.schedule)
    print("\n--- Hard Constraint Validation ---")
    print(f"Feasible:         {val['feasible']}")
    print(f"Total Violations: {val['total_violations']}")
    for k, v in val["violations"].items():
        print(f"  - {k}: {v}")

    # Metrics calculation
    metrics = calculate_metrics(
        problem=problem,
        schedule=result.schedule,
        solver_time=result.solve_time,
        objective_value=result.objective_value
    )

    print("\n--- Rostering Quality & Fairness Metrics ---")
    print(f"Coverage:              {metrics['coverage_pct']:.2f}%")
    print(f"Total Staffed:         {metrics['covered_demand']} / {metrics['total_demand']}")
    print(f"Jain Fairness Index:   {metrics['jain_fairness_index']:.4f}")
    print(f"Workload Std Dev:      {metrics['std_total_shifts']:.3f} shifts")
    print(f"Night Shift Std Dev:   {metrics['std_night_shifts']:.3f} shifts")
    print(f"Weekend Shift Std Dev: {metrics['std_weekend_shifts']:.3f} shifts")
    print(f"Overstaffing:          {metrics['overstaff']} shifts")

    # Record experiment result
    res_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
    os.makedirs(res_dir, exist_ok=True)
    out_path = os.path.join(res_dir, "experiment_a_normal.json")
    with open(out_path, "w") as f:
        json.dump(metrics, f, indent=2)
    print(f"\nResults saved to {out_path}")
    print("=" * 70)
    return metrics


if __name__ == "__main__":
    run_experiment_normal()
