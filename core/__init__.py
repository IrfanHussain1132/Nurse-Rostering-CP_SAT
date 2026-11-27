"""Core optimization and rostering modules powered by Google OR-Tools CP-SAT."""
from .data_loader import load_problem, RosteringProblem, Nurse
from .cpsat_model import build_cpsat_model
from .solver import solve_roster, CPSATSolverResult
from .validator import validate_schedule
from .metrics import calculate_metrics, jain_fairness_index
from .repair import repair_schedule, rebuild_schedule
from .rolling_horizon import RollingHorizonManager

__all__ = [
    "load_problem",
    "RosteringProblem",
    "Nurse",
    "build_cpsat_model",
    "solve_roster",
    "CPSATSolverResult",
    "validate_schedule",
    "calculate_metrics",
    "jain_fairness_index",
    "repair_schedule",
    "rebuild_schedule",
    "RollingHorizonManager",
]
