"""Soft constraints and multi-objective formulation for CP-SAT nurse rostering."""
from typing import Dict, Any, List, Optional
import numpy as np
from ortools.sat.python import cp_model

from config import (
    OFF, MORNING, EVENING, NIGHT, N_SHIFTS,
    WEIGHT_WORKLOAD, WEIGHT_NIGHT, WEIGHT_WEEKEND,
    WEIGHT_PREFERENCE, WEIGHT_OVERSTAFF, WEIGHT_DISRUPTION
)
from .data_loader import RosteringProblem


def add_soft_objectives(
    model: cp_model.CpModel,
    problem: RosteringProblem,
    x: Dict[tuple, cp_model.IntVar],
    w: Dict[tuple, cp_model.IntVar],
    reference_schedule: Optional[np.ndarray] = None,
    frozen_days_limit: int = 0,
    frozen_mask: Optional[np.ndarray] = None
) -> Dict[str, Any]:
    """Builds and attaches soft-constraint penalty terms to the CP-SAT objective.

    Returns:
        Dict containing objective terms and change variables for telemetry.
    """
    N = problem.num_nurses
    D = problem.num_days
    objective_terms = []
    telemetry = {
        "dev_workload": [],
        "dev_night": [],
        "dev_weekend": [],
        "pref_penalties": [],
        "overstaff_vars": [],
        "change_vars": []
    }

    # --------------------------------------------------------------------------
    # SOFT CONSTRAINT 1: Workload Fairness
    # Target = total demand / N (adjusted for availability if nurse was on leave)
    # --------------------------------------------------------------------------
    total_demand = int(np.sum(problem.demand[problem.start_day:]))
    base_target = max(1, round(total_demand / N))
    dev_workload_vars = []

    for n in range(N):
        total_shifts_n = model.NewIntVar(0, D, f"total_shifts_{n}")
        model.Add(total_shifts_n == sum(w[n, d] for d in range(problem.start_day, D)))
        
        # Adjust target proportionally if nurse had scheduled leave
        avail_ratio = float(np.sum(problem.avail[n, problem.start_day:])) / max(1, (D - problem.start_day))
        target_n = max(0, round(base_target * avail_ratio))

        dev_w = model.NewIntVar(0, D, f"dev_workload_{n}")
        model.AddAbsEquality(dev_w, total_shifts_n - target_n)
        dev_workload_vars.append(dev_w)
        objective_terms.append(WEIGHT_WORKLOAD * dev_w)

    telemetry["dev_workload"] = dev_workload_vars

    # --------------------------------------------------------------------------
    # SOFT CONSTRAINT 2: Night Shift Fairness
    # --------------------------------------------------------------------------
    total_night_demand = int(np.sum(problem.demand[problem.start_day:, NIGHT]))
    target_night = max(1, round(total_night_demand / N))
    dev_night_vars = []

    for n in range(N):
        nights_n = model.NewIntVar(0, D, f"nights_{n}")
        model.Add(nights_n == sum(x[n, d, NIGHT] for d in range(problem.start_day, D)))

        dev_ng = model.NewIntVar(0, D, f"dev_night_{n}")
        model.AddAbsEquality(dev_ng, nights_n - target_night)
        dev_night_vars.append(dev_ng)
        objective_terms.append(WEIGHT_NIGHT * dev_ng)

    telemetry["dev_night"] = dev_night_vars

    # --------------------------------------------------------------------------
    # SOFT CONSTRAINT 3: Weekend Shift Fairness
    # --------------------------------------------------------------------------
    weekend_days = [d for d in range(problem.start_day, D) if problem.weekend[d]]
    if weekend_days:
        total_weekend_demand = int(np.sum(problem.demand[weekend_days, :]))
        target_weekend = max(1, round(total_weekend_demand / N))
        dev_weekend_vars = []

        for n in range(N):
            weekend_n = model.NewIntVar(0, len(weekend_days), f"weekend_shifts_{n}")
            model.Add(weekend_n == sum(w[n, d] for d in weekend_days))

            dev_wk = model.NewIntVar(0, len(weekend_days), f"dev_weekend_{n}")
            model.AddAbsEquality(dev_wk, weekend_n - target_weekend)
            dev_weekend_vars.append(dev_wk)
            objective_terms.append(WEIGHT_WEEKEND * dev_wk)

        telemetry["dev_weekend"] = dev_weekend_vars

    # --------------------------------------------------------------------------
    # SOFT CONSTRAINT 4: Nurse Preferences
    # --------------------------------------------------------------------------
    pref_penalty_vars = []
    for pref in problem.preferences:
        n = pref["nurse_idx"]
        d = pref["day"]
        s = pref["shift"]
        p_type = pref["type"]
        weight = pref.get("weight", 2)

        if d < problem.start_day or d >= D:
            continue

        if p_type == "day_off":
            # Nurse requested day off -> penalize working that day
            pref_penalty_vars.append(weight * w[n, d])
        elif p_type == "undesired" and s in [MORNING, EVENING, NIGHT]:
            # Nurse dislikes this specific shift
            pref_penalty_vars.append(weight * x[n, d, s])
        elif p_type == "preferred" and s in [MORNING, EVENING, NIGHT]:
            # Nurse preferred this shift -> penalize non-assignment
            # penalty = weight * (1 - x[n, d, s])
            penalty_var = model.NewIntVar(0, 1, f"missed_pref_{n}_{d}_{s}")
            model.Add(penalty_var == 1 - x[n, d, s])
            pref_penalty_vars.append(weight * penalty_var)

    if pref_penalty_vars:
        for p in pref_penalty_vars:
            objective_terms.append(WEIGHT_PREFERENCE * p)
    telemetry["pref_penalties"] = pref_penalty_vars

    # --------------------------------------------------------------------------
    # SOFT CONSTRAINT 5: Overstaffing Minimization
    # Penalize assigning more nurses than the minimum demand
    # --------------------------------------------------------------------------
    overstaff_vars = []
    for d in range(problem.start_day, D):
        for s in range(N_SHIFTS):
            demand_ds = int(problem.demand[d, s])
            overstaff_ds = model.NewIntVar(0, N, f"overstaff_{d}_{s}")
            # overstaff_ds >= sum(x[n, d, s]) - demand[d, s]
            model.Add(overstaff_ds >= sum(x[n, d, s] for n in range(N)) - demand_ds)
            overstaff_vars.append(overstaff_ds)
            objective_terms.append(WEIGHT_OVERSTAFF * overstaff_ds)

    telemetry["overstaff_vars"] = overstaff_vars

    # --------------------------------------------------------------------------
    # SOFT CONSTRAINT 6 & REPAIR: Disruption Minimization
    # If reference_schedule is provided, penalize changing previous assignments
    # --------------------------------------------------------------------------
    change_vars = []
    if reference_schedule is not None:
        for n in range(N):
            for d in range(problem.start_day, D):
                # Only penalize unfrozen cells (frozen cells are fixed by hard constraints)
                is_frozen_day = (d < frozen_days_limit)
                is_masked_frozen = (frozen_mask is not None and frozen_mask[n, d])
                if is_frozen_day or is_masked_frozen:
                    continue

                old_val = int(reference_schedule[n, d])
                change_nd = model.NewBoolVar(f"change_{n}_{d}")

                if old_val == OFF:
                    # Was OFF before; changed if worked now
                    model.Add(change_nd == w[n, d])
                else:
                    # Was working old_val before; changed if NOT working old_val now
                    model.Add(change_nd == 1 - x[n, d, old_val])

                change_vars.append(change_nd)
                objective_terms.append(WEIGHT_DISRUPTION * change_nd)

    telemetry["change_vars"] = change_vars

    # Attach total combined objective to model
    if objective_terms:
        model.Minimize(sum(objective_terms))

    return telemetry
