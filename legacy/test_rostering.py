import numpy as np
import pytest

from src import config as C
from src import data_gen, demand_model
from src.constraints import can_assign, is_feasible, violations
from src.fitness import fitness
from src.ga import run_ga
from src.metrics import disruption, evaluate
from src.operators import fix_and_fill
from src.problem import Problem, build_problem
from src.repair import apply_disruption, repair_schedule


def tiny_problem(N=10, D=14, demand=(2, 2, 1)):
    return Problem(N, D, np.ones((N, D), bool), np.tile(np.array(demand), (D, 1)),
                   np.tile(np.array([1, 1, 1]), (D, 1)), np.arange(N) < 6,
                   np.array([(d % 7) >= 5 for d in range(D)]))


# ---------------- constraint validator ----------------
def test_empty_schedule_is_understaffed():
    P = tiny_problem()
    S = np.full((P.n_nurses, P.n_days), C.OFF)
    v = violations(P, S)
    assert v["understaffed"] == 14 * 5 and not is_feasible(P, S)


def test_rest_transition_detected():
    P = tiny_problem(demand=(0, 0, 0))
    P.skill_req[:] = 0
    S = np.full((P.n_nurses, P.n_days), C.OFF)
    S[0, 0], S[0, 1] = C.NIGHT, C.MORNING
    assert violations(P, S)["rest_transition"] == 1


def test_unavailable_weekly_and_consecutive_detected():
    P = tiny_problem(demand=(0, 0, 0))
    P.skill_req[:] = 0
    P.avail[1, 3] = False
    S = np.full((P.n_nurses, P.n_days), C.OFF)
    S[1, 3] = C.MORNING
    S[2, 0:6] = C.MORNING            # 6 consecutive days -> consecutive + weekly violation
    v = violations(P, S)
    assert v["unavailable"] == 1 and v["consecutive_days"] >= 1 and v["weekly_limit"] >= 1


def test_can_assign_blocks_bad_moves():
    P = tiny_problem()
    S = np.full((P.n_nurses, P.n_days), C.OFF)
    S[0, 0] = C.NIGHT
    assert not can_assign(P, S, 0, 1, C.MORNING)
    assert can_assign(P, S, 0, 1, C.NIGHT)


# ---------------- repair operator + GA ----------------
def test_fix_and_fill_produces_feasible_roster():
    P = tiny_problem()
    S = fix_and_fill(P, np.full((P.n_nurses, P.n_days), C.OFF), np.random.default_rng(0),
                     np.zeros((P.n_nurses, P.n_days), bool))
    assert is_feasible(P, S)


def test_fix_and_fill_respects_frozen_cells():
    P = tiny_problem()
    S = np.full((P.n_nurses, P.n_days), C.OFF)
    S[0, 2] = C.EVENING
    frozen = np.zeros_like(S, bool)
    frozen[0, 2] = True
    out = fix_and_fill(P, S, np.random.default_rng(1), frozen)
    assert out[0, 2] == C.EVENING


def test_ga_is_feasible_and_improves():
    P = tiny_problem()
    S, info = run_ga(P, seed=0, pop_size=16, generations=15)
    assert is_feasible(P, S)
    assert info["history"][-1] <= info["history"][0]


# ---------------- demand model ----------------
def test_demand_forecast_shape():
    data_gen.generate()
    f = demand_model.forecast("2026-09-28")
    assert f.shape == (C.HORIZON_DAYS, 3) and (f.values > 0).all()


# ---------------- repair with minimal disruption ----------------
def test_repair_keeps_past_and_unaffected_days_unchanged():
    data_gen.generate()
    P = build_problem("2026-09-28", demand_model.forecast("2026-09-28"))
    S, _ = run_ga(P, seed=0, pop_size=16, generations=15)
    n = int(np.argmax((S[:, 5:8] >= 0).sum(1)))
    P2, aff = apply_disruption(P, absences=[(n, 5, 7)])
    R, info = repair_schedule(P2, S, aff, today=4, seed=0, pop=12, generations=10)
    assert is_feasible(P2, R)
    assert (R[:, :4] == S[:, :4]).all()                    # executed past untouched
    dpct, changed = disruption(S, R)
    assert dpct < 0.30                                     # far less than a full re-plan
