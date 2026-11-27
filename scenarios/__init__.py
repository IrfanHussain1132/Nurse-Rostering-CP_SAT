"""Scenarios package: demand scenarios and operational disruption scenarios."""
from .demand_scenarios import (
    DEMAND_SCENARIOS,
    get_demand_scenario,
    get_available_demand_scenarios
)
from .disruption_scenarios import (
    DISRUPTION_SCENARIOS,
    get_disruption_scenario,
    apply_scenario
)

__all__ = [
    "DEMAND_SCENARIOS",
    "get_demand_scenario",
    "get_available_demand_scenarios",
    "DISRUPTION_SCENARIOS",
    "get_disruption_scenario",
    "apply_scenario"
]
