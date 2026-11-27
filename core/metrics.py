"""Evaluation metrics: fairness, coverage, disruption, and workload statistics."""
from typing import Dict, Any, Tuple
import numpy as np

from config import OFF, NIGHT, N_SHIFTS
from .data_loader import RosteringProblem
from .validator import validate_schedule


def jain_fairness_index(values: np.ndarray) -> float:
    """Calculates Jain's Fairness Index:
    J = (sum(x_i))^2 / (n * sum(x_i^2))
    Range is (0, 1.0], where 1.0 indicates perfect equality.
    """
    x = np.asarray(values, dtype=float)
    n = len(x)
    if n == 0:
        return 1.0
    sum_x = np.sum(x)
    sum_sq = np.sum(x ** 2)
    if sum_sq == 0:
        return 1.0
    return float((sum_x ** 2) / (n * sum_sq))


def calculate_workload_stats(
    problem: RosteringProblem,
    schedule: np.ndarray
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Calculates total shifts, night shifts, and weekend shifts per nurse."""
    N, D = schedule.shape
    worked = (schedule >= 0)
    total_shifts = np.sum(worked, axis=1).astype(float)
    night_shifts = np.sum(schedule == NIGHT, axis=1).astype(float)
    weekend_shifts = np.sum(worked & problem.weekend[None, :], axis=1).astype(float)
    return total_shifts, night_shifts, weekend_shifts


def calculate_coverage(problem: RosteringProblem, schedule: np.ndarray) -> Tuple[float, int, int]:
    """Calculates coverage percentage, total required, and total satisfied."""
    D = schedule.shape[1]
    total_needed = 0
    total_satisfied = 0
    for d in range(problem.start_day, D):
        for s in range(N_SHIFTS):
            req = int(problem.demand[d, s])
            assigned = int(np.sum(schedule[:, d] == s))
            total_needed += req
            total_satisfied += min(assigned, req)

    pct = (total_satisfied / total_needed * 100.0) if total_needed > 0 else 100.0
    return float(pct), total_needed, total_satisfied


def calculate_disruption(old_schedule: np.ndarray, new_schedule: np.ndarray) -> Tuple[int, float]:
    """Calculates number of changed assignments and disruption percentage."""
    if old_schedule is None or new_schedule is None:
        return 0, 0.0
    changed = int(np.sum(old_schedule != new_schedule))
    total_old = int(np.sum(old_schedule >= 0))
    pct = (changed / total_old * 100.0) if total_old > 0 else 0.0
    return changed, float(pct)


def calculate_metrics(
    problem: RosteringProblem,
    schedule: np.ndarray,
    reference_schedule: np.ndarray = None,
    solver_time: float = 0.0,
    objective_value: float = 0.0
) -> Dict[str, Any]:
    """Comprehensive evaluation dictionary for a roster."""
    val_res = validate_schedule(problem, schedule)
    total_shifts, night_shifts, weekend_shifts = calculate_workload_stats(problem, schedule)
    cov_pct, needed, satisfied = calculate_coverage(problem, schedule)

    # Overstaffing
    overstaff_count = 0
    for d in range(problem.start_day, schedule.shape[1]):
        for s in range(N_SHIFTS):
            req = int(problem.demand[d, s])
            assigned = int(np.sum(schedule[:, d] == s))
            if assigned > req:
                overstaff_count += (assigned - req)

    changed, disruption_pct = 0, 0.0
    if reference_schedule is not None:
        changed, disruption_pct = calculate_disruption(reference_schedule, schedule)

    return {
        "feasible": val_res["feasible"],
        "hard_violations": val_res["total_violations"],
        "violation_details": val_res["violations"],
        "coverage_pct": round(cov_pct, 2),
        "total_demand": needed,
        "covered_demand": satisfied,
        "overstaff": overstaff_count,
        "jain_fairness_index": round(jain_fairness_index(total_shifts), 4),
        "total_shifts_per_nurse": total_shifts.tolist(),
        "night_shifts_per_nurse": night_shifts.tolist(),
        "weekend_shifts_per_nurse": weekend_shifts.tolist(),
        "shifts_min": int(np.min(total_shifts)),
        "shifts_max": int(np.max(total_shifts)),
        "std_total_shifts": round(float(np.std(total_shifts)), 3),
        "std_night_shifts": round(float(np.std(night_shifts)), 3),
        "std_weekend_shifts": round(float(np.std(weekend_shifts)), 3),
        "solver_time": round(solver_time, 3),
        "objective_value": round(objective_value, 2),
        "changed_assignments": changed,
        "disruption_pct": round(disruption_pct, 2)
    }
