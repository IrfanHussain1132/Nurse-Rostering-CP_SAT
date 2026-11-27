"""Central configuration: shifts, hard-constraint limits, GA parameters, weights.

Everything you may want to tune (and explain in the review) lives here.
"""

# ---- Shift coding -----------------------------------------------------------
OFF = -1
MORNING, EVENING, NIGHT = 0, 1, 2
SHIFT_NAMES = ["M", "E", "N"]
N_SHIFTS = 3
SHIFT_LABEL = {OFF: "Off", MORNING: "M", EVENING: "E", NIGHT: "N"}

# ---- Hard constraints -------------------------------------------------------
# (previous-day shift, next-day shift) pairs that give too little rest.
FORBIDDEN_TRANSITIONS = {(EVENING, MORNING), (NIGHT, MORNING), (NIGHT, EVENING)}
MAX_SHIFTS_PER_WEEK = 5      # in any rolling 7-day window
MAX_CONSECUTIVE_DAYS = 5     # consecutive working days

# ---- Synthetic-data settings ------------------------------------------------
N_NURSES = 24
SKILLED_FRACTION = 0.35      # nurses with an extra skill (e.g. ICU / senior)
HISTORY_DAYS = 730           # two years of demand history
HORIZON_DAYS = 14            # planning window (rolling horizon)
FROZEN_DAYS_ON_REPAIR = 3    # days from "today" that are already committed
RATIO = {MORNING: 6, EVENING: 7, NIGHT: 10}   # patients per nurse
SKILLED_REQ = {MORNING: 1, EVENING: 1, NIGHT: 1}  # min skilled nurses / shift

# ---- Demand model -----------------------------------------------------------
LAG_DAYS = 14                # features only use info available 14 days ahead
SAFETY_QUANTILE = 0.80       # buffer for demand uncertainty (residual quantile)

# ---- Genetic Algorithm ------------------------------------------------------
GA_POP = 40
GA_GENERATIONS = 100
GA_TOURNAMENT = 3
GA_ELITE = 2
GA_CROSSOVER_P = 0.8
GA_MUTATION_P = 0.35
GA_MUTATION_OPS = 3          # random edits per mutated individual

# ---- Fitness weights (lower fitness = better) -------------------------------
W_HARD = 1000.0              # per hard-constraint violation
W_STD_TOTAL = 6.0            # unfairness: std of (availability-normalised) load
W_STD_NIGHT = 4.0
W_STD_WEEKEND = 4.0
W_OVERSTAFF = 1.5            # each nurse above required demand
W_DISRUPTION = 3.0           # each assignment changed vs reference schedule
