"""Fitness = big penalty for hard violations + soft objectives (fairness, overstaffing, disruption).
Lower is better."""
import numpy as np

from . import config as C
from .constraints import violations


def workload_stats(P, S):
    worked = S >= 0
    total = worked.sum(axis=1).astype(float)
    nights = (S == C.NIGHT).sum(axis=1).astype(float)
    weekends = (worked & P.weekend[None, :]).sum(axis=1).astype(float)
    avail_days = np.maximum(P.avail.sum(axis=1), 1)
    load = total / avail_days                       # availability-normalised load
    return total, nights, weekends, load


def jain_index(x):
    x = np.asarray(x, float)
    return float((x.sum() ** 2) / (len(x) * (x ** 2).sum())) if (x ** 2).sum() > 0 else 1.0


def overstaff(P, S):
    over = 0
    for d in range(P.start_day, S.shape[1]):
        for s in range(C.N_SHIFTS):
            over += max(0, int((S[:, d] == s).sum()) - int(P.demand[d, s]))
    return over


def disruption_count(S, ref):
    """Number of (nurse, day) cells whose assignment differs from the reference schedule."""
    return int(np.sum(S != ref))


def fitness(P, S, ref=None):
    hard = sum(violations(P, S).values())
    total, nights, weekends, load = workload_stats(P, S)
    f = C.W_HARD * hard
    f += C.W_STD_TOTAL * float(np.std(load)) * 10          # load ratio ~0.6 -> scale x10
    f += C.W_STD_NIGHT * float(np.std(nights))
    f += C.W_STD_WEEKEND * float(np.std(weekends))
    f += C.W_OVERSTAFF * overstaff(P, S)
    if ref is not None:
        f += C.W_DISRUPTION * disruption_count(S, ref)
    return float(f)
