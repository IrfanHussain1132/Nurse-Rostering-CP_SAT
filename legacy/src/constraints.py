"""Hard-constraint validation.

Schedule representation:  S = int array (N nurses, D days); value = -1 (off) or 0/1/2 (M/E/N).
One shift per nurse per day is guaranteed by the representation itself.
"""
import numpy as np

from . import config as C


def violations(P, S):
    """Return dict {constraint_name: count}. Total = sum(values). 0 => feasible."""
    N, D = S.shape
    worked = S >= 0
    v = {}
    v["unavailable"] = int(np.sum(worked & ~P.avail))

    trans = 0
    for a, b in C.FORBIDDEN_TRANSITIONS:
        trans += int(np.sum((S[:, :-1] == a) & (S[:, 1:] == b)))
    v["rest_transition"] = trans

    excess = 0
    if D >= 7:
        cs = np.concatenate([np.zeros((N, 1), int), np.cumsum(worked, axis=1)], axis=1)
        win = cs[:, 7:] - cs[:, :-7]
        excess = int(np.sum(np.maximum(win - C.MAX_SHIFTS_PER_WEEK, 0)))
    v["weekly_limit"] = excess

    run = np.zeros(N, int)
    consec = 0
    for d in range(D):
        run = (run + 1) * worked[:, d]
        consec += int(np.sum(run > C.MAX_CONSECUTIVE_DAYS))
    v["consecutive_days"] = consec

    short = skill_short = 0
    for d in range(P.start_day, D):
        for s in range(C.N_SHIFTS):
            on = S[:, d] == s
            short += max(0, int(P.demand[d, s]) - int(on.sum()))
            skill_short += max(0, int(P.skill_req[d, s]) - int((on & P.skilled).sum()))
    v["understaffed"] = short
    v["skill_shortage"] = skill_short
    return v


def total_violations(P, S):
    return sum(violations(P, S).values())


def is_feasible(P, S):
    return total_violations(P, S) == 0


def can_assign(P, S, n, d, s):
    """Would assigning shift s to nurse n on day d (currently OFF) keep hard constraints OK?"""
    D = S.shape[1]
    if not P.avail[n, d]:
        return False
    if d > 0 and S[n, d - 1] >= 0 and (int(S[n, d - 1]), s) in C.FORBIDDEN_TRANSITIONS:
        return False
    if d < D - 1 and S[n, d + 1] >= 0 and (s, int(S[n, d + 1])) in C.FORBIDDEN_TRANSITIONS:
        return False
    # consecutive working days
    left = 0
    i = d - 1
    while i >= 0 and S[n, i] >= 0:
        left += 1
        i -= 1
    right = 0
    i = d + 1
    while i < D and S[n, i] >= 0:
        right += 1
        i += 1
    if left + 1 + right > C.MAX_CONSECUTIVE_DAYS:
        return False
    # weekly window
    for w in range(max(0, d - 6), min(d, D - 7) + 1):
        if int((S[n, w:w + 7] >= 0).sum()) + 1 > C.MAX_SHIFTS_PER_WEEK:
            return False
    return True
