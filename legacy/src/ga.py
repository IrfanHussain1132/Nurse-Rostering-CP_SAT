"""Genetic Algorithm for nurse rostering.

Chromosome : integer matrix S (nurses x days), values -1 (off) / 0 M / 1 E / 2 N.
Population : GA_POP schedules, initialised by *randomised* greedy construction (diverse but
             already mostly feasible).
Fitness    : see fitness.py (hard violations dominate, then fairness / overstaff / disruption).
Selection  : tournament.       Crossover : day-block (each day's column comes from parent A or B).
Mutation   : random swap / re-assign edits.
Repair     : fix_and_fill() after crossover/mutation  ("Constraint Repair" box in the pipeline).

Optional arguments make the same GA reusable for schedule repair:
  frozen : boolean mask of cells that must not change (committed past / unaffected assignments)
  ref    : reference schedule; changed cells are penalised (schedule disruption)
  base   : values used for frozen cells (defaults to ref, or all-off)
  seeds  : schedules to insert into the initial population
"""
import time
import numpy as np

from . import config as C
from .fitness import fitness
from .operators import fix_and_fill


def _make_valid(P, S, base, frozen, rng, jitter=2.0):
    S[frozen] = base[frozen]
    return fix_and_fill(P, S, rng, frozen, jitter)


def _crossover(a, b, rng):
    D = a.shape[1]
    mask = rng.random(D) < 0.5
    child = a.copy()
    child[:, mask] = b[:, mask]
    return child


def _mutate(P, S, frozen, rng):
    N, D = S.shape
    for _ in range(C.GA_MUTATION_OPS):
        d = int(rng.integers(0, D))
        if rng.random() < 0.5:                       # swap two nurses' assignments on a day
            n1, n2 = rng.integers(0, N, size=2)
            if n1 != n2 and not frozen[n1, d] and not frozen[n2, d]:
                S[n1, d], S[n2, d] = S[n2, d], S[n1, d]
        else:                                        # re-assign a single cell
            n = int(rng.integers(0, N))
            if not frozen[n, d]:
                S[n, d] = int(rng.integers(-1, C.N_SHIFTS))
    return S


def run_ga(P, seed=0, ref=None, frozen=None, seeds=None, base=None, pop_size=C.GA_POP,
           generations=C.GA_GENERATIONS, verbose=False):
    rng = np.random.default_rng(seed)
    N, D = P.n_nurses, P.n_days
    if base is None:
        base = ref.copy() if ref is not None else np.full((N, D), C.OFF, dtype=int)
    if frozen is None:
        frozen = np.zeros((N, D), dtype=bool)
    t0 = time.time()

    # ---- initial population ----
    pop = []
    for s in (seeds or []):
        pop.append(_make_valid(P, s.copy(), base, frozen, rng, jitter=0.0))
    while len(pop) < pop_size:
        S = base.copy()
        if ref is None:
            S[:] = C.OFF                       # build from scratch, keep only frozen cells
            S[frozen] = base[frozen]
        else:
            # start from the reference so that few cells change; add a little random noise
            S = base.copy()
            S = _mutate(P, S, frozen, rng) if rng.random() < 0.5 else S
        pop.append(_make_valid(P, S, base, frozen, rng))
    fit = [fitness(P, S, ref) for S in pop]

    history = []
    for g in range(generations):
        order = np.argsort(fit)
        elite = [pop[i].copy() for i in order[:C.GA_ELITE]]
        elite_fit = [fit[i] for i in order[:C.GA_ELITE]]
        history.append(float(fit[order[0]]))
        if verbose and g % 20 == 0:
            print(f"  gen {g:3d}  best fitness {fit[order[0]]:.2f}")
        new_pop, new_fit = elite, elite_fit
        while len(new_pop) < pop_size:
            def tour():
                idx = rng.integers(0, len(pop), size=C.GA_TOURNAMENT)
                return pop[min(idx, key=lambda i: fit[i])]
            a, b = tour(), tour()
            child = _crossover(a, b, rng) if rng.random() < C.GA_CROSSOVER_P else a.copy()
            if rng.random() < C.GA_MUTATION_P:
                child = _mutate(P, child, frozen, rng)
            child = _make_valid(P, child, base, frozen, rng)
            new_pop.append(child)
            new_fit.append(fitness(P, child, ref))
        pop, fit = new_pop, new_fit

    best = int(np.argmin(fit))
    history.append(float(fit[best]))
    return pop[best], {"history": history, "fitness": float(fit[best]), "time": time.time() - t0}
