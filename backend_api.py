"""
Flask REST API for Nurse Rostering CP-SAT System.
This file is a NEW API layer -- it does NOT modify any existing files.
It imports and uses the existing core modules as-is.
"""
import sys
import os
import traceback
from typing import Any, Dict, Optional

# Ensure the project root is on sys.path so all existing imports work
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, request, jsonify
from flask_cors import CORS
import numpy as np

from config import (
    OFF, MORNING, EVENING, NIGHT, N_SHIFTS,
    SHIFT_NAMES, SHIFT_COLORS,
    DEFAULT_HORIZON_DAYS, DEFAULT_MAX_CONSECUTIVE_DAYS, DEFAULT_MAX_WEEKLY_SHIFTS,
    WEIGHT_WORKLOAD, WEIGHT_NIGHT, WEIGHT_WEEKEND, WEIGHT_PREFERENCE,
    WEIGHT_OVERSTAFF, WEIGHT_DISRUPTION,
    SOLVER_TIME_LIMIT_SECONDS
)
from core.data_loader import load_problem, RosteringProblem
from core.solver import solve_roster
from core.validator import validate_schedule
from core.metrics import calculate_metrics
from core.repair import repair_schedule, rebuild_schedule, apply_disruptions
from scenarios.demand_scenarios import get_available_demand_scenarios, get_demand_scenario

app = Flask(__name__)
CORS(app)  # Allow React frontend to call this API

# ---------------------------------------------------------------------------
# In-memory session store (keyed by session_id sent from frontend)
# ---------------------------------------------------------------------------
_sessions: Dict[str, Dict[str, Any]] = {}


def _numpy_to_python(obj):
    """Recursively convert numpy types to Python native types for JSON serialisation."""
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, dict):
        return {k: _numpy_to_python(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_numpy_to_python(i) for i in obj]
    return obj


def _problem_to_dict(problem: RosteringProblem) -> Dict[str, Any]:
    """Serialise a RosteringProblem to a JSON-safe dict."""
    nurses = []
    for i, n in enumerate(problem.nurses):
        leave_days = [d for d in range(problem.num_days) if not problem.avail[i, d]]
        nurses.append({
            "nurse_id": n.nurse_id,
            "name": n.name,
            "skills": n.skills,
            "is_skilled": n.is_skilled,
            "max_weekly_shifts": n.max_weekly_shifts,
            "max_consecutive_days": n.max_consecutive_days,
            "leave_days": leave_days,
        })

    demand = []
    for d in range(problem.num_days):
        is_weekend = bool(problem.weekend[d])
        day_type = "Weekend" if is_weekend else "Weekday"
        demand.append({
            "day": d,
            "day_label": "Day " + str(d) + " (" + day_type + ")",
            "is_weekend": is_weekend,
            "morning": int(problem.demand[d, MORNING]),
            "evening": int(problem.demand[d, EVENING]),
            "night": int(problem.demand[d, NIGHT]),
            "total": int(np.sum(problem.demand[d])),
        })

    return {
        "num_nurses": problem.num_nurses,
        "num_days": problem.num_days,
        "scenario_name": problem.scenario_name,
        "icu_skilled_count": int(np.sum(problem.skilled)),
        "nurses": nurses,
        "demand": demand,
        "nurse_ids": problem.nurse_ids,
        "nurse_names": problem.nurse_names,
    }


def _schedule_to_list(schedule: Optional[np.ndarray]) -> Optional[list]:
    """Convert the (N, D) numpy schedule to a nested Python list."""
    if schedule is None:
        return None
    return schedule.tolist()


def _get_session(session_id: str) -> Dict[str, Any]:
    if session_id not in _sessions:
        _sessions[session_id] = {}
    return _sessions[session_id]


# ---------------------------------------------------------------------------
# ROUTES
# ---------------------------------------------------------------------------

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "engine": "Google OR-Tools CP-SAT"})


@app.route("/api/scenarios", methods=["GET"])
def list_scenarios():
    """Return available demand scenarios."""
    scenarios = get_available_demand_scenarios()
    details = []
    for name in scenarios:
        info = get_demand_scenario(name, num_days=14)
        details.append({
            "name": name,
            "label": info["name"],
            "description": info["description"],
            "total_required_shifts": info["total_required_shifts"],
        })
    return jsonify({"scenarios": details})


@app.route("/api/config", methods=["GET"])
def get_config():
    """Return solver configuration and constraint weights."""
    return jsonify({
        "shift_names": {str(k): v for k, v in SHIFT_NAMES.items()},
        "shift_colors": SHIFT_COLORS,
        "defaults": {
            "horizon_days": DEFAULT_HORIZON_DAYS,
            "max_consecutive_days": DEFAULT_MAX_CONSECUTIVE_DAYS,
            "max_weekly_shifts": DEFAULT_MAX_WEEKLY_SHIFTS,
            "solver_time_limit": SOLVER_TIME_LIMIT_SECONDS,
        },
        "weights": {
            "workload": WEIGHT_WORKLOAD,
            "night": WEIGHT_NIGHT,
            "weekend": WEIGHT_WEEKEND,
            "preference": WEIGHT_PREFERENCE,
            "overstaff": WEIGHT_OVERSTAFF,
            "disruption": WEIGHT_DISRUPTION,
        }
    })


@app.route("/api/problem", methods=["POST"])
def load_problem_endpoint():
    """
    Load or reload the problem for a given scenario and horizon.
    Body: { "session_id": str, "scenario": str, "horizon_days": int }
    """
    body = request.get_json(force=True) or {}
    session_id = body.get("session_id", "default")
    scenario = body.get("scenario", "Normal")
    horizon_days = int(body.get("horizon_days", DEFAULT_HORIZON_DAYS))

    try:
        problem = load_problem(scenario=scenario, num_days=horizon_days)
        sess = _get_session(session_id)
        sess["problem"] = problem
        sess["schedule"] = None
        sess["metrics"] = None
        sess["solver_result"] = None
        sess["repaired_schedule"] = None
        sess["repair_metrics"] = None
        sess["repair_meta"] = None

        return jsonify({
            "success": True,
            "problem": _problem_to_dict(problem),
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e), "trace": traceback.format_exc()}), 500


@app.route("/api/solve", methods=["POST"])
def solve():
    """
    Trigger CP-SAT solver.
    Body: { "session_id": str, "time_limit": float }
    Returns: solver result + metrics + schedule matrix
    """
    body = request.get_json(force=True) or {}
    session_id = body.get("session_id", "default")
    time_limit = float(body.get("time_limit", SOLVER_TIME_LIMIT_SECONDS))

    sess = _get_session(session_id)
    problem = sess.get("problem")
    if problem is None:
        return jsonify({"success": False, "error": "Problem not loaded. Call /api/problem first."}), 400

    try:
        res = solve_roster(problem=problem, time_limit=time_limit)

        if res.is_feasible:
            metrics = calculate_metrics(
                problem=problem,
                schedule=res.schedule,
                solver_time=res.solve_time,
                objective_value=res.objective_value,
            )
            sess["schedule"] = res.schedule
            sess["solver_result"] = res
            sess["metrics"] = metrics
            sess["repaired_schedule"] = None
            sess["repair_metrics"] = None

            return jsonify({
                "success": True,
                "is_feasible": True,
                "status": res.status,
                "solve_time": res.solve_time,
                "objective_value": res.objective_value,
                "best_bound": res.best_objective_bound,
                "schedule": _schedule_to_list(res.schedule),
                "metrics": _numpy_to_python(metrics),
                "info": _numpy_to_python(res.info),
            })
        else:
            return jsonify({
                "success": True,
                "is_feasible": False,
                "status": res.status,
                "solve_time": res.solve_time,
                "schedule": None,
                "metrics": None,
            })
    except Exception as e:
        return jsonify({"success": False, "error": str(e), "trace": traceback.format_exc()}), 500


@app.route("/api/schedule", methods=["GET"])
def get_schedule():
    """
    Return the current schedule + metrics for a session.
    Query params: session_id
    """
    session_id = request.args.get("session_id", "default")
    sess = _get_session(session_id)
    schedule = sess.get("schedule")
    metrics = sess.get("metrics")
    solver_result = sess.get("solver_result")

    if schedule is None:
        return jsonify({"success": True, "has_schedule": False})

    return jsonify({
        "success": True,
        "has_schedule": True,
        "schedule": _schedule_to_list(schedule),
        "metrics": _numpy_to_python(metrics) if metrics else None,
        "status": solver_result.status if solver_result else None,
        "solve_time": solver_result.solve_time if solver_result else None,
        "objective_value": solver_result.objective_value if solver_result else None,
    })


@app.route("/api/repair", methods=["POST"])
def repair():
    """
    Apply disruption and run localized schedule repair.
    Body: {
        "session_id": str,
        "disrupt_type": "single_absence" | "multiple_absences" | "demand_surge",
        "today_op": int,
        "affected_nurse_id": str (optional),
        "absence_day": int (optional),
        "surge_day": int (optional),
        "run_full_comparison": bool
    }
    """
    body = request.get_json(force=True) or {}
    session_id = body.get("session_id", "default")
    sess = _get_session(session_id)

    problem = sess.get("problem")
    orig_sched = sess.get("schedule")

    if problem is None or orig_sched is None:
        return jsonify({"success": False, "error": "No schedule loaded. Solve first."}), 400

    disrupt_type = body.get("disrupt_type", "single_absence")
    today_op = int(body.get("today_op", 4))
    run_full = bool(body.get("run_full_comparison", True))

    absence_days = []
    demand_surge = []

    try:
        if disrupt_type == "single_absence":
            nurse_id = body.get("affected_nurse_id", problem.nurse_ids[4])
            absence_day = int(body.get("absence_day", today_op + 3))
            if nurse_id in problem.nurse_ids:
                n_idx = problem.nurse_ids.index(nurse_id)
                absence_days = [(n_idx, absence_day, absence_day)]

        elif disrupt_type == "multiple_absences":
            n3_idx = problem.nurse_ids.index("N03") if "N03" in problem.nurse_ids else 2
            n10_idx = problem.nurse_ids.index("N10") if "N10" in problem.nurse_ids else 9
            absence_days = [
                (n3_idx, today_op + 2, today_op + 3),
                (n10_idx, today_op + 3, today_op + 3),
            ]

        elif disrupt_type == "demand_surge":
            surge_day = int(body.get("surge_day", today_op + 2))
            demand_surge = [(surge_day, MORNING, 2), (surge_day, EVENING, 1)]

        P_dis, affected_days = apply_disruptions(
            problem=problem,
            absences=absence_days,
            demand_deltas=demand_surge,
        )

        repaired_sched, repair_meta = repair_schedule(
            problem=P_dis,
            reference_schedule=orig_sched,
            affected_days=affected_days,
            today=today_op,
        )

        repair_metrics = calculate_metrics(
            problem=P_dis,
            schedule=repaired_sched,
            reference_schedule=orig_sched,
            solver_time=repair_meta["time"],
        )

        sess["repaired_schedule"] = repaired_sched
        sess["repair_metrics"] = repair_metrics
        sess["repair_meta"] = repair_meta
        sess["repaired_problem"] = P_dis

        result = {
            "success": True,
            "repaired_schedule": _schedule_to_list(repaired_sched),
            "original_schedule": _schedule_to_list(orig_sched),
            "changed_mask": (repaired_sched != orig_sched).tolist(),
            "repair_meta": _numpy_to_python(repair_meta),
            "repair_metrics": _numpy_to_python(repair_metrics),
            "affected_days": affected_days,
        }

        if run_full:
            rebuild_sched, rebuild_meta = rebuild_schedule(
                problem=P_dis,
                reference_schedule=orig_sched,
                today=today_op,
            )
            result["rebuild_meta"] = _numpy_to_python(rebuild_meta)

        return jsonify(result)

    except Exception as e:
        return jsonify({"success": False, "error": str(e), "trace": traceback.format_exc()}), 500


@app.route("/api/benchmark", methods=["POST"])
def benchmark():
    """
    Run multi-scenario benchmark (Low / Normal / High).
    Body: { "horizon_days": int, "time_limit": float }
    """
    body = request.get_json(force=True) or {}
    horizon_days = int(body.get("horizon_days", DEFAULT_HORIZON_DAYS))
    time_limit = float(body.get("time_limit", 15.0))

    scenarios_to_run = ["Low", "Normal", "High"]
    results = {}

    try:
        for sc_name in scenarios_to_run:
            p_sc = load_problem(scenario=sc_name, num_days=horizon_days)
            res_sc = solve_roster(p_sc, time_limit=time_limit)
            if res_sc.is_feasible:
                m_sc = calculate_metrics(
                    p_sc, res_sc.schedule,
                    solver_time=res_sc.solve_time,
                    objective_value=res_sc.objective_value,
                )
                results[sc_name] = _numpy_to_python(m_sc)
                results[sc_name]["status"] = res_sc.status
                results[sc_name]["scenario"] = sc_name

        return jsonify({"success": True, "results": results})
    except Exception as e:
        return jsonify({"success": False, "error": str(e), "trace": traceback.format_exc()}), 500


@app.route("/api/nurses", methods=["GET"])
def get_nurses():
    """Return nurse list for a session."""
    session_id = request.args.get("session_id", "default")
    sess = _get_session(session_id)
    problem = sess.get("problem")
    if problem is None:
        return jsonify({"success": False, "error": "Problem not loaded."}), 400
    nurses = []
    for i, n in enumerate(problem.nurses):
        leave_days = [d for d in range(problem.num_days) if not problem.avail[i, d]]
        nurses.append({
            "nurse_id": n.nurse_id,
            "name": n.name,
            "skills": n.skills,
            "is_skilled": n.is_skilled,
            "max_weekly_shifts": n.max_weekly_shifts,
            "max_consecutive_days": n.max_consecutive_days,
            "leave_days": leave_days,
        })
    return jsonify({"success": True, "nurses": nurses, "nurse_ids": problem.nurse_ids})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
