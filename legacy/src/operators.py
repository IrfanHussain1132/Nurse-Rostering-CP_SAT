"""Constraint-repair operator used inside the GA (and by the repair module).

fix_and_fill(P, S, rng, frozen):
  1. remove assignments that break hard constraints (only in non-frozen cells)
  2. greedily fill understaffed shifts (skill requirement first), picking the eligible nurse
     with the lowest current load (+ random jitter for population diversity)
"""
import numpy as np

from . import config as C
from .constraints import can_assign


def _clear_violations(P, S, frozen):
    N, D = S.shape
    # unavailable
    S[(S >= 0) & ~P.avail & ~frozen] = C.OFF
    # forbidden transitions (drop the later shift if possible, else the earlier one)
    for d in range(1, D):
        for a, b in C.FORBIDDEN_TRANSITIONS:
            for n in np.where((S[:, d - 1] == a) & (S[:, d] == b))[0]:
                if not frozen[n, d]:
                    S[n, d] = C.OFF
                elif not frozen[n, d - 1]:
                    S[n, d - 1] = C.OFF
    # weekly window / consecutive-day limits
    for n in range(N):
        for _ in range(D * 2):
            changed = False
            if D >= 7:
                worked = S[n] >= 0
                for w in range(D - 6):
                    if worked[w:w + 7].sum() > C.MAX_SHIFTS_PER_WEEK:
                        cand = [d for d in range(w, w + 7) if worked[d] and not frozen[n, d]]
                        if cand:
                            S[n, cand[len(cand) // 2]] = C.OFF   # break the run near the middle
                            changed = True
                        break
            if changed:
                continue
            run = 0
            for d in range(D):
                run = run + 1 if S[n, d] >= 0 else 0
                if run > C.MAX_CONSECUTIVE_DAYS:
                    cand = [x for x in range(d - run + 1, d + 1) if not frozen[n, x]]
                    if cand:
                        S[n, cand[len(cand) // 2]] = C.OFF
                        changed = True
                    break
            if not changed:
                break


def _fill(P, S, rng, frozen, jitter, balance=True):
    N, D = S.shape
    for d in range(P.start_day, D):
        for s in range(C.N_SHIFTS):
            def candidates(skilled_only):
                idx = np.where((S[:, d] == C.OFF) & P.avail[:, d] & ~frozen[:, d])[0]
                if skilled_only:
                    idx = idx[P.skilled[idx]]
                if not balance:              # naive rule-based baseline: first available nurse
                    return idx
                load = (S[idx] >= 0).sum(axis=1) + rng.random(len(idx)) * jitter
                return idx[np.argsort(load)]

            # skill requirement first
            while int(((S[:, d] == s) & P.skilled).sum()) < P.skill_req[d, s]:
                for n in candidates(True):
                    if can_assign(P, S, n, d, s):
                        S[n, d] = s
                        break
                else:
                    break
            # then headcount
            while int((S[:, d] == s).sum()) < P.demand[d, s]:
                for n in candidates(False):
                    if can_assign(P, S, n, d, s):
                        S[n, d] = s
                        break
                else:
                    break


def fix_and_fill(P, S, rng, frozen, jitter=2.0, balance=True):
    _clear_violations(P, S, frozen)
    _fill(P, S, rng, frozen, jitter, balance)
    return S
