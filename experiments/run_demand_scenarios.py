"""Experiments B & C: Demand Uncertainty Evaluation (Low, Normal, High scenarios)."""
import os
import sys
import json
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.data_loader import load_problem
from core.solver import solve_roster
from core.validator import validate_schedule
from core.metrics import calculate_metrics


def run_demand_scenarios_experiment():
    print("=" * 80)
    print("EXPERIMENTS B & C: Scenario-Based Demand Uncertainty Evaluation")
    print("=" * 80)

    scenarios = ["Low", "Normal", "High"]
    summary = []

    for sc in scenarios:
        print(f"\n>>> Running Scenario: {sc} Demand <<<")
        problem = load_problem(scenario=sc, num_days=14)
        result = solve_roster(problem=problem, time_limit=30.0)

        if not result.is_feasible:
            print(f"FAILED: Scenario {sc} was infeasible!")
            continue

        val = validate_schedule(problem, result.schedule)
        metrics = calculate_metrics(
            problem=problem,
            schedule=result.schedule,
            solver_time=result.solve_time,
            objective_value=result.objective_value
        )

        row = {
            "Scenario": sc,
            "Solver Status": result.status,
            "Hard Violations": val["total_violations"],
            "Coverage (%)": metrics["coverage_pct"],
            "Total Shifts Staffed": metrics["covered_demand"],
            "Total Demand": metrics["total_demand"],
            "Jain Fairness Index": metrics["jain_fairness_index"],
            "Workload Std Dev": metrics["std_total_shifts"],
            "Night Std Dev": metrics["std_night_shifts"],
            "Weekend Std Dev": metrics["std_weekend_shifts"],
            "Objective Score": metrics["objective_value"],
            "Solver Time (s)": metrics["solver_time"]
        }
        summary.append(row)

        print(f"Status: {result.status} | Violations: {val['total_violations']} | Coverage: {metrics['coverage_pct']:.1f}%")
        print(f"Jain Fairness: {metrics['jain_fairness_index']:.4f} | Workload Std: {metrics['std_total_shifts']:.2f}")
        print(f"Solve Time: {metrics['solver_time']:.2f}s | Objective: {metrics['objective_value']:.1f}")

    df_summary = pd.DataFrame(summary)
    print("\n" + "=" * 80)
    print("DEMAND SCENARIOS BENCHMARK SUMMARY TABLE:")
    print("=" * 80)
    print(df_summary.to_string(index=False))

    res_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
    os.makedirs(res_dir, exist_ok=True)
    out_path = os.path.join(res_dir, "demand_scenarios_comparison.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nSaved summary to {out_path}")
    return summary


if __name__ == "__main__":
    run_demand_scenarios_experiment()
