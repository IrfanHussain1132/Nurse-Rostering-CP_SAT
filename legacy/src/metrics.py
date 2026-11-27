"""Evaluation metrics for a schedule (feeds slides 9-11)."""
import numpy as np

from . import config as C
from .constraints import violations
from .fitness import workload_stats, jain_index, overstaff


def coverage(P, S):
    need = got = 0
    for d in range(P.start_day, S.shape[1]):
        for s in range(C.N_SHIFTS):
            need += int(P.demand[d, s])
            got += min(int((S[:, d] == s).sum()), int(P.demand[d, s]))
    return got / need if need else 1.0


def disruption(old, new):
    """Changed assignments / total assignments in the old schedule (slide-7 formula)."""
    changed = int(np.sum(old != new))
    total = int(np.sum(old >= 0))
    return changed / total if total else 0.0, changed


def evaluate(P, S):
    v = violations(P, S)
    total, nights, weekends, load = workload_stats(P, S)
    return {
        "feasible": int(sum(v.values()) == 0),
        "hard_violations": int(sum(v.values())),
        "violation_detail": v,
        "coverage_pct": 100 * coverage(P, S),
        "overstaff": overstaff(P, S),
        "jain_total_shifts": jain_index(total),
        "shifts_min": int(total.min()), "shifts_max": int(total.max()),
        "std_total_shifts": float(np.std(total)),
        "std_night_shifts": float(np.std(nights)),
        "std_weekend_shifts": float(np.std(weekends)),
    }
