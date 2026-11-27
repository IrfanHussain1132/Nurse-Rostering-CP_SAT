"""Experiments D, E, F: Disruption scenarios and Static vs Localized Repair baseline comparison."""
import os
import sys
import json
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.data_loader import load_problem
from core.solver import solve_roster
from core.validator import validate_schedule
from core.metrics import calculate_metrics
from core.repair import repair_schedule, rebuild_schedule, apply_disruptions
from scenarios.disruption_scenarios import apply_scenario, DISRUPTION_SCENARIOS


def run_repair_experiments():
    print("=" * 90)
    print("EXPERIMENTS D, E, F: DISRUPTION & REPAIR (LOCALIZED CP-SAT vs STATIC RE-PLAN)")
    print("=" * 90)

    # 1. Generate Baseline Normal Roster
    print("\n[Step 1] Generating Baseline Normal Roster (14 days)...")
    base_problem = load_problem(scenario="Normal", num_days=14)
    base_result = solve_roster(base_problem, time_limit=30.0)
    assert base_result.is_feasible, "Baseline roster could not be generated!"
    base_sched = base_result.schedule

    base_val = validate_schedule(base_problem, base_sched)
    print(f"Baseline Feasible: {base_val['feasible']} (Violations: {base_val['total_violations']})")

    today = 4  # Days 0..3 are executed/frozen history

    test_scenarios = [
        ("scenario_1", "Experiment D: Single Nurse Absence"),
        ("scenario_2", "Experiment E: Multiple Nurse Absences"),
        ("scenario_4", "Experiment F: Multi-Day Demand Increase")
    ]

    all_records = []

    for sc_id, sc_title in test_scenarios:
        print("\n" + "-" * 85)
        print(f">>> {sc_title} ({sc_id}) <<<")
        print("-" * 85)

        if sc_id == "scenario_1":
            # Select a nurse who is actually scheduled to work on Day 7
            working_on_d7 = [n for n in range(base_problem.num_nurses) if base_sched[n, 7] >= 0]
            target_nurse = working_on_d7[0] if working_on_d7 else 4
            target_nid = base_problem.nurse_ids[target_nurse]
            print(f"Selecting active nurse {target_nid} on Day 7 for absence injection.")
            dis_problem, affected_days = apply_disruptions(base_problem, absences=[(target_nurse, 7, 7)])
            desc = f"Single nurse {target_nid} falls ill on Day 7 while actively scheduled."
        else:
            dis_problem, affected_days, desc = apply_scenario(base_problem, sc_id)
        print(f"Description: {desc}")
        print(f"Affected Days: {affected_days}")

        # Method 1: Localized CP-SAT Repair (Rolling-Horizon with Disruption Minimization)
        print("\n--- Running Method 1: Localized CP-SAT Repair ---")
        rep_sched, rep_meta = repair_schedule(
            problem=dis_problem,
            reference_schedule=base_sched,
            affected_days=affected_days,
            today=today,
            time_limit=15.0
        )
        rep_val = validate_schedule(dis_problem, rep_sched)
        rep_metrics = calculate_metrics(
            problem=dis_problem,
            schedule=rep_sched,
            reference_schedule=base_sched,
            solver_time=rep_meta["time"]
        )

        print(f"Strategy: {rep_meta.get('strategy')} | Window Used: {rep_meta.get('window', 'full')}")
        print(f"Feasible: {rep_val['feasible']} | Violations: {rep_val['total_violations']}")
        print(f"Changed Assignments: {rep_metrics['changed_assignments']} | Disruption: {rep_metrics['disruption_pct']:.2f}%")
        print(f"Repair Solve Time: {rep_meta['time']:.3f} s")

        # Method 2: Static CP-SAT (Full Re-plan of future from today)
        print("\n--- Running Method 2: Static CP-SAT (Full Future Re-plan) ---")
        static_sched, static_meta = rebuild_schedule(
            problem=dis_problem,
            reference_schedule=base_sched,
            today=today,
            time_limit=25.0
        )
        static_val = validate_schedule(dis_problem, static_sched)
        static_metrics = calculate_metrics(
            problem=dis_problem,
            schedule=static_sched,
            reference_schedule=base_sched,
            solver_time=static_meta["time"]
        )

        print(f"Strategy: {static_meta.get('strategy')}")
        print(f"Feasible: {static_val['feasible']} | Violations: {static_val['total_violations']}")
        print(f"Changed Assignments: {static_metrics['changed_assignments']} | Disruption: {static_metrics['disruption_pct']:.2f}%")
        print(f"Static Solve Time: {static_meta['time']:.3f} s")

        all_records.append({
            "Experiment": sc_title,
            "Method": "Localized CP-SAT Repair",
            "Solver Status": rep_meta.get("status", "FEASIBLE"),
            "Hard Violations": rep_val["total_violations"],
            "Coverage (%)": rep_metrics["coverage_pct"],
            "Total Assignments": rep_metrics["covered_demand"],
            "Jain Fairness": rep_metrics["jain_fairness_index"],
            "Night Std Dev": rep_metrics["std_night_shifts"],
            "Weekend Std Dev": rep_metrics["std_weekend_shifts"],
            "Changed Assignments": rep_metrics["changed_assignments"],
            "Disruption (%)": rep_metrics["disruption_pct"],
            "Solve Time (s)": rep_metrics["solver_time"]
        })

        all_records.append({
            "Experiment": sc_title,
            "Method": "Static CP-SAT (Full Re-plan)",
            "Solver Status": static_meta.get("status", "FEASIBLE"),
            "Hard Violations": static_val["total_violations"],
            "Coverage (%)": static_metrics["coverage_pct"],
            "Total Assignments": static_metrics["covered_demand"],
            "Jain Fairness": static_metrics["jain_fairness_index"],
            "Night Std Dev": static_metrics["std_night_shifts"],
            "Weekend Std Dev": static_metrics["std_weekend_shifts"],
            "Changed Assignments": static_metrics["changed_assignments"],
            "Disruption (%)": static_metrics["disruption_pct"],
            "Solve Time (s)": static_metrics["solver_time"]
        })

    df_records = pd.DataFrame(all_records)
    print("\n" + "=" * 90)
    print("STATIC CP-SAT vs LOCALIZED REPAIR BENCHMARK COMPARISON TABLE:")
    print("=" * 90)
    print(df_records.to_string(index=False))

    res_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
    os.makedirs(res_dir, exist_ok=True)
    out_path = os.path.join(res_dir, "repair_experiments_comparison.json")
    with open(out_path, "w") as f:
        json.dump(all_records, f, indent=2)
    print(f"\nSaved results to {out_path}")
    return all_records


if __name__ == "__main__":
    run_repair_experiments()
