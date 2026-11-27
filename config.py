"""Central configuration for CP-SAT Nurse Rostering.

Defines shift codes, forbidden transitions, default constraints,
and multi-objective soft constraint penalty weights.
All tunable parameters live in this file.
"""

# ==============================================================================
# SHIFT DEFINITIONS
# ==============================================================================
OFF = -1
MORNING = 0
EVENING = 1
NIGHT = 2

SHIFT_CODES = [MORNING, EVENING, NIGHT]
SHIFT_NAMES = {
    MORNING: "Morning",
    EVENING: "Evening",
    NIGHT: "Night",
    OFF: "Off"
}
SHIFT_SHORT_NAMES = {
    MORNING: "M",
    EVENING: "E",
    NIGHT: "N",
    OFF: "Off"
}
N_SHIFTS = 3

# Shift display colors for Streamlit & Plotly visualizations
SHIFT_COLORS = {
    "Morning": "#F6C85F",
    "Evening": "#6F9FD8",
    "Night": "#5B4B8A",
    "Off": "#E0E0E0",
    "M": "#F6C85F",
    "E": "#6F9FD8",
    "N": "#5B4B8A"
}

# ==============================================================================
# HARD CONSTRAINT PARAMETERS
# ==============================================================================
# Shift transitions forbidden due to mandatory minimum rest between shifts:
# - Night on day d followed by Morning on day d+1 (insufficient rest after night duty)
# - Evening on day d followed by Morning on day d+1 (quick return < 11-12 hours)
# - Night on day d followed by Evening on day d+1 (circadian recovery)
FORBIDDEN_TRANSITIONS = [
    (NIGHT, MORNING),
    (EVENING, MORNING),
    (NIGHT, EVENING)
]

# Standard labor regulations
DEFAULT_MAX_CONSECUTIVE_DAYS = 5   # Max consecutive days a nurse can work without a rest day
DEFAULT_MAX_WEEKLY_SHIFTS = 5      # Max shifts a nurse can work in any rolling 7-day window
DEFAULT_HORIZON_DAYS = 14          # Standard 2-week planning horizon
DEFAULT_FROZEN_DAYS = 3            # Past/committed days that cannot be modified during repair

# ==============================================================================
# SOFT CONSTRAINT OBJECTIVE WEIGHTS
# ==============================================================================
# Higher weight means the CP-SAT optimizer places higher priority on minimizing that penalty.

WEIGHT_WORKLOAD = 10
# Penalizes deviations from average workload across nurses (ensures equal total shift distribution)

WEIGHT_NIGHT = 8
# Penalizes imbalance in night shifts (prevents night-shift fatigue clustering on few nurses)

WEIGHT_WEEKEND = 5
# Penalizes unequal weekend shift distribution among all nurses

WEIGHT_PREFERENCE = 3
# Penalizes assigning a shift or day that conflicts with a nurse's stated negative preferences

WEIGHT_OVERSTAFF = 2
# Penalizes assigning nurses above the minimum staffing requirement (conserves hospital resources)

WEIGHT_DISRUPTION = 20
# Heavily penalizes modifying existing assignments during localized schedule repair to preserve roster stability

# ==============================================================================
# SOLVER PARAMETERS
# ==============================================================================
SOLVER_TIME_LIMIT_SECONDS = 30.0   # Maximum time in seconds allocated to CP-SAT solver per run
SOLVER_NUM_WORKERS = 8             # Number of parallel search threads (adapted for multi-core laptop CPU)
REPAIR_TIME_LIMIT_SECONDS = 15.0   # Time limit for localized repair attempts

# ==============================================================================
# LOCALIZED REPAIR PARAMETERS
# ==============================================================================
REPAIR_INITIAL_MARGIN = 2          # Window padding around disrupted days: [d_min - margin, d_max + margin]
REPAIR_MAX_MARGIN = 6              # Maximum window expansion before escalating to full re-plan
