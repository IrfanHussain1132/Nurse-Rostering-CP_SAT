"""Rolling-Horizon Planning and Execution framework."""
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List, Tuple
import numpy as np

from config import DEFAULT_HORIZON_DAYS, DEFAULT_FROZEN_DAYS
from .data_loader import RosteringProblem
from .solver import solve_roster, CPSATSolverResult
from .repair import repair_schedule
from .metrics import calculate_metrics


@dataclass
class RollingHorizonState:
    current_day: int
    horizon_length: int
    schedule: np.ndarray
    problem: RosteringProblem
    history_log: List[Dict[str, Any]] = field(default_factory=list)


class RollingHorizonManager:
    """Manages the lifecycle of a rolling-horizon schedule:
    OBSERVE -> OPTIMIZE -> EXECUTE -> UPDATE -> NEXT HORIZON
    """

    def __init__(self, initial_problem: RosteringProblem, horizon_length: int = DEFAULT_HORIZON_DAYS):
        self.horizon_length = horizon_length
        self.problem = initial_problem.copy()
        self.current_day = 0
        self.schedule: Optional[np.ndarray] = None
        self.history: List[Dict[str, Any]] = []

    def generate_initial_roster(self, time_limit: float = 30.0) -> CPSATSolverResult:
        """Step 1: Generate the initial baseline roster for horizon [0, horizon_length)."""
        res = solve_roster(
            problem=self.problem,
            reference_schedule=None,
            frozen_days_limit=0,
            time_limit=time_limit
        )
        if res.is_feasible:
            self.schedule = res.schedule.copy()
            self.history.append({
                "action": "initial_roster",
                "day": self.current_day,
                "status": res.status,
                "time": res.solve_time,
                "metrics": calculate_metrics(self.problem, self.schedule, solver_time=res.solve_time)
            })
        return res

    def freeze_past_assignments(self, cutoff_day: Optional[int] = None) -> np.ndarray:
        """Returns a boolean mask where True indicates assignments frozen in the past."""
        if cutoff_day is None:
            cutoff_day = self.current_day
        N = self.problem.num_nurses
        D = self.problem.num_days
        mask = np.zeros((N, D), dtype=bool)
        mask[:, :cutoff_day] = True
        return mask

    def advance_horizon(
        self,
        days_executed: int = DEFAULT_FROZEN_DAYS,
        new_demand: Optional[np.ndarray] = None,
        new_avail: Optional[np.ndarray] = None
    ) -> CPSATSolverResult:
        """Step 2: Commit executed days, shift the operational window forward, and re-optimize future."""
        if self.schedule is None:
            raise RuntimeError("Cannot advance horizon: no initial schedule exists.")

        self.current_day = min(self.problem.num_days, self.current_day + days_executed)

        # Update problem state if new forecasts or availability are provided
        if new_demand is not None:
            self.problem.demand = new_demand.copy()
        if new_avail is not None:
            self.problem.avail = new_avail.copy()

        # Re-solve future days with past days strictly frozen
        res = solve_roster(
            problem=self.problem,
            reference_schedule=self.schedule,
            frozen_days_limit=self.current_day,
            time_limit=20.0
        )

        if res.is_feasible:
            self.schedule = res.schedule.copy()
            self.history.append({
                "action": "advance_horizon",
                "day": self.current_day,
                "days_advanced": days_executed,
                "status": res.status,
                "metrics": calculate_metrics(self.problem, self.schedule, solver_time=res.solve_time)
            })
        return res

    def handle_disruption(
        self,
        absences: Optional[List[Tuple[int, int, int]]] = None,
        demand_deltas: Optional[List[Tuple[int, int, int]]] = None
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        """Handles an in-flight disruption using localized schedule repair."""
        if self.schedule is None:
            raise RuntimeError("Cannot repair: no existing schedule.")

        affected_days = set()
        # Apply disruptions to problem
        if absences:
            for n_idx, s_d, e_d in absences:
                for d in range(s_d, e_d + 1):
                    if 0 <= d < self.problem.num_days:
                        self.problem.avail[n_idx, d] = False
                        affected_days.add(d)

        if demand_deltas:
            for d, s, delta in demand_deltas:
                if 0 <= d < self.problem.num_days:
                    self.problem.demand[d, s] = max(0, self.problem.demand[d, s] + delta)
                    affected_days.add(d)

        repaired, meta = repair_schedule(
            problem=self.problem,
            reference_schedule=self.schedule,
            affected_days=sorted(list(affected_days)),
            today=self.current_day
        )
        self.schedule = repaired.copy()
        self.history.append({
            "action": "repair_disruption",
            "day": self.current_day,
            "metadata": meta,
            "metrics": calculate_metrics(self.problem, self.schedule)
        })
        return self.schedule, meta
