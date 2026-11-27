"""Rolling-horizon schedule repair with minimal disruption.

Idea: when a disruption happens on day `today` of the plan
  1. days < today are already executed -> frozen
  2. only the days touched by the disruption (+1 day margin for rest rules) are re-optimised
  3. everything else is frozen, so unaffected assignments are guaranteed unchanged
  4. a small GA (seeded with a greedy repair) minimises fitness INCLUDING a disruption penalty
  5. if the small window cannot restore feasibility, the window is widened step by step and, as a
     last resort, the remaining horizon is re-planned (reported via info["fallback_full_replan"])
"""
import time
import numpy as np

from . import config as C
from .ga import run_ga
from .constraints import total_violations
from .operators import fix_and_fill


def apply_disruption(P, absences=None, demand_delta=None):
    """absences: list of (nurse_idx, day_from, day_to) inclusive.
    demand_delta: dict {(day, shift): +/-k}.  Returns (new problem, affected_days set)."""
    P2 = P.copy()
    affected = set()
    for n, a, b in (absences or []):
        P2.avail[n, a:b + 1] = False
        affected.update(range(a, b + 1))
    for (d, s), k in (demand_delta or {}).items():
        P2.demand[d, s] = max(0, P2.demand[d, s] + k)
        affected.add(d)
    return P2, affected


def _repair_once(P2, old, affected, today, margin, seed, pop, generations, use_ga):
    N, D = old.shape
    lo = max(today, min(affected) - margin)
    hi = min(D - 1, max(affected) + margin)
    frozen = np.ones((N, D), dtype=bool)
    frozen[:, lo:hi + 1] = False                    # free window
    frozen[:, :today] = True                        # never touch the past

    S = old.copy()
    S[(S >= 0) & ~P2.avail & ~frozen] = C.OFF       # remove assignments that became invalid
    rng = np.random.default_rng(seed)
    greedy = fix_and_fill(P2, S.copy(), rng, frozen, jitter=0.0)
    if not use_ga:
        return greedy, {"free_cells": int((~frozen).sum())}
    best, info = run_ga(P2, seed=seed, ref=old, frozen=frozen, seeds=[greedy],
                        pop_size=pop, generations=generations)
    info["free_cells"] = int((~frozen).sum())
    return best, info


def repair_schedule(P2, old, affected, today, seed=0, pop=24, generations=40, use_ga=True,
                    margins=(1, 3, 7, 99)):
    """P2 = problem AFTER the disruption; old = schedule before it.
    Starts with the smallest re-optimisation window and only widens it (margin +/- days around the
    affected days) if the result still has hard-constraint violations -> minimal disruption first."""
    t0 = time.time()
    for m in margins:
        best, info = _repair_once(P2, old, affected, today, m, seed, pop, generations, use_ga)
        if total_violations(P2, best) == 0:
            break
    info["fallback_full_replan"] = False
    if use_ga and total_violations(P2, best) > 0:
        # last resort: local repair cannot restore feasibility -> re-plan the whole remaining horizon
        best, info2 = rebuild_schedule(P2, old, today, seed=seed, generations=generations * 2)
        info.update(info2)
        info["fallback_full_replan"] = True
    info["time"] = time.time() - t0
    info["margin_used"] = m
    return best, info


def rebuild_schedule(P2, old, today, seed=0, generations=C.GA_GENERATIONS):
    """Comparison baseline: re-plan EVERYTHING from `today` on from scratch (past days frozen)."""
    t0 = time.time()
    N, D = old.shape
    frozen = np.zeros((N, D), dtype=bool)
    frozen[:, :today] = True
    best, info = run_ga(P2, seed=seed, ref=None, frozen=frozen, base=old, generations=generations)
    info["time"] = time.time() - t0
    return best, info
