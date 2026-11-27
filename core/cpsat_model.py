"""Model construction: builds OR-Tools CpModel with decision variables, constraints, and objective."""
from typing import Dict, Tuple, Optional, Any
import numpy as np
from ortools.sat.python import cp_model

from config import N_SHIFTS
from .data_loader import RosteringProblem
from .constraints import add_hard_constraints
from .objective import add_soft_objectives


def build_cpsat_model(
    problem: RosteringProblem,
    reference_schedule: Optional[np.ndarray] = None,
    frozen_days_limit: int = 0,
    frozen_mask: Optional[np.ndarray] = None
) -> Tuple[cp_model.CpModel, Dict[tuple, cp_model.IntVar], Dict[tuple, cp_model.IntVar], Dict[str, Any]]:
    """Constructs the complete CP-SAT optimization model for nurse rostering.

    Args:
        problem: RosteringProblem instance.
        reference_schedule: Prior schedule matrix (N, D) if performing localized repair.
        frozen_days_limit: Days < frozen_days_limit are hard-frozen to reference_schedule.
        frozen_mask: Boolean matrix (N, D) where True marks cells hard-frozen.

    Returns:
        Tuple: (model, x_vars, w_vars, telemetry_info)
    """
    model = cp_model.CpModel()
    N = problem.num_nurses
    D = problem.num_days

    # --------------------------------------------------------------------------
    # DECISION VARIABLES
    # x[n, d, s] = 1 if nurse n works shift s on day d, else 0
    # w[n, d]    = 1 if nurse n works any shift on day d, else 0
    # --------------------------------------------------------------------------
    x: Dict[tuple, cp_model.IntVar] = {}
    w: Dict[tuple, cp_model.IntVar] = {}

    for n in range(N):
        for d in range(D):
            w[n, d] = model.NewBoolVar(f"w_{n}_{d}")
            for s in range(N_SHIFTS):
                x[n, d, s] = model.NewBoolVar(f"x_{n}_{d}_{s}")

    # Attach all Hard Constraints
    add_hard_constraints(
        model=model,
        problem=problem,
        x=x,
        w=w,
        frozen_schedule=reference_schedule,
        frozen_days_limit=frozen_days_limit,
        frozen_mask=frozen_mask
    )

    # Attach Soft Objectives (Fairness, Preferences, Overstaffing, Disruption)
    telemetry = add_soft_objectives(
        model=model,
        problem=problem,
        x=x,
        w=w,
        reference_schedule=reference_schedule,
        frozen_days_limit=frozen_days_limit,
        frozen_mask=frozen_mask
    )

    return model, x, w, telemetry
