"""Disruption scenarios for evaluating schedule repair and resilience."""
from typing import Dict, Any, List, Tuple, Optional
from config import MORNING, EVENING, NIGHT
from core.data_loader import RosteringProblem
from core.repair import apply_disruptions

DISRUPTION_SCENARIOS: Dict[str, Dict[str, Any]] = {
    "scenario_1": {
        "id": "scenario_1",
        "name": "Single Nurse Absence",
        "description": "A single nurse (e.g. Nurse N05) falls acutely ill on Day 7.",
        "absences": [("N05", 7, 7)],
        "demand_deltas": []
    },
    "scenario_2": {
        "id": "scenario_2",
        "name": "Multiple Nurse Absences",
        "description": "Two nurses simultaneously unavailable (N03 on Days 6-7, N10 on Day 7).",
        "absences": [("N03", 6, 7), ("N10", 7, 7)],
        "demand_deltas": []
    },
    "scenario_3": {
        "id": "scenario_3",
        "name": "Single-Day Demand Surge",
        "description": "Sudden patient surge on Day 8 requiring +2 Morning and +1 Evening staff.",
        "absences": [],
        "demand_deltas": [(8, MORNING, 2), (8, EVENING, 1)]
    },
    "scenario_4": {
        "id": "scenario_4",
        "name": "Multiple-Day Demand Increase",
        "description": "Sustained influx over Days 8-10 with +1 nurse required on all Morning and Evening shifts.",
        "absences": [],
        "demand_deltas": [
            (8, MORNING, 1), (8, EVENING, 1),
            (9, MORNING, 1), (9, EVENING, 1),
            (10, MORNING, 1), (10, EVENING, 1)
        ]
    },
    "scenario_5": {
        "id": "scenario_5",
        "name": "Normal Schedule (No Disruption)",
        "description": "Stable baseline execution without unexpected absences or surges.",
        "absences": [],
        "demand_deltas": []
    }
}


def get_disruption_scenario(scenario_id: str) -> Optional[Dict[str, Any]]:
    return DISRUPTION_SCENARIOS.get(scenario_id)


def apply_scenario(problem: RosteringProblem, scenario_id: str) -> Tuple[RosteringProblem, List[int], str]:
    """Applies a predefined disruption scenario to the problem.

    Returns:
        Tuple: (modified_problem, affected_days, scenario_description)
    """
    scen = DISRUPTION_SCENARIOS.get(scenario_id, DISRUPTION_SCENARIOS["scenario_5"])
    
    # Map nurse IDs to indices
    id_to_idx = {nid: i for i, nid in enumerate(problem.nurse_ids)}
    absences_idx = []
    for nid, s_d, e_d in scen["absences"]:
        if nid in id_to_idx:
            absences_idx.append((id_to_idx[nid], s_d, e_d))

    mod_problem, affected_days = apply_disruptions(
        problem=problem,
        absences=absences_idx,
        demand_deltas=scen["demand_deltas"]
    )

    return mod_problem, affected_days, scen["description"]
