"""Demand Uncertainty Scenarios (Scenario-Based Staffing Requirements).

Replaces machine learning/black-box forecasts with robust scenario-based planning:
- LOW: Reduced inpatient census / elective surgeries paused.
- NORMAL: Standard operating conditions and baseline occupancy.
- HIGH: Surge capacity / epidemic / seasonal influenza peak.
"""
from typing import Dict, Any, List
import numpy as np

from config import MORNING, EVENING, NIGHT, N_SHIFTS, DEFAULT_HORIZON_DAYS

DEMAND_SCENARIOS: Dict[str, Dict[str, Any]] = {
    "Normal": {
        "name": "Normal Demand",
        "description": "Baseline hospital operations with typical bed occupancy (80-85%).",
        "weekday_demand": {MORNING: 4, EVENING: 4, NIGHT: 2},
        "weekend_demand": {MORNING: 4, EVENING: 3, NIGHT: 2},
        "skilled_req": {MORNING: 1, EVENING: 1, NIGHT: 1}
    },
    "Low": {
        "name": "Low Demand",
        "description": "Lower bed occupancy (60-70%), minimal emergency admissions, elective pauses.",
        "weekday_demand": {MORNING: 3, EVENING: 3, NIGHT: 2},
        "weekend_demand": {MORNING: 3, EVENING: 2, NIGHT: 2},
        "skilled_req": {MORNING: 1, EVENING: 1, NIGHT: 1}
    },
    "High": {
        "name": "High Demand",
        "description": "Surge conditions (95%+ occupancy), seasonal peak, emergency department overflow.",
        "weekday_demand": {MORNING: 5, EVENING: 5, NIGHT: 3},
        "weekend_demand": {MORNING: 5, EVENING: 4, NIGHT: 3},
        "skilled_req": {MORNING: 2, EVENING: 1, NIGHT: 1}
    }
}


def get_available_demand_scenarios() -> List[str]:
    return list(DEMAND_SCENARIOS.keys())


def get_demand_scenario(scenario_name: str, num_days: int = DEFAULT_HORIZON_DAYS) -> Dict[str, Any]:
    """Generates the (D, S) demand and skill_requirement matrices for a chosen scenario."""
    if scenario_name not in DEMAND_SCENARIOS:
        scenario_name = "Normal"

    scen = DEMAND_SCENARIOS[scenario_name]
    demand_matrix = np.zeros((num_days, N_SHIFTS), dtype=int)
    skill_matrix = np.zeros((num_days, N_SHIFTS), dtype=int)

    for d in range(num_days):
        is_weekend = (d % 7 == 5 or d % 7 == 6)
        pattern = scen["weekend_demand"] if is_weekend else scen["weekday_demand"]
        skilled_pat = scen["skilled_req"]

        for s in range(N_SHIFTS):
            demand_matrix[d, s] = pattern[s]
            skill_matrix[d, s] = skilled_pat[s]

    return {
        "name": scen["name"],
        "description": scen["description"],
        "demand": demand_matrix,
        "skill_req": skill_matrix,
        "total_required_shifts": int(np.sum(demand_matrix))
    }
