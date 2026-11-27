"""End-to-end pipeline + experiments.  Produces every number/figure needed for Review-2.

    python run_pipeline.py              # 5 seeds (about 4-6 minutes)
    python run_pipeline.py --seeds 2    # quick check

Outputs (results/):
    demand_model_metrics.json     XGBoost vs naive baseline (real, measured)
    scenario_runs.csv             every individual run
    summary_table.csv             mean over seeds  -> paste into Slide 10
    schedule_normal.csv           example roster
    fig_*.png                     screenshots for the slides
"""
import argparse
import json
import os

import numpy as np
import pandas as pd

from src import config as C
from src import data_gen, demand_model
from src.constraints import total_violations
from src.fitness import jain_index
from src.ga import run_ga
from src.metrics import disruption, evaluate
from src.operators import fix_and_fill
from src.plots import convergence, grouped_bars, schedule_heatmap
from src.problem import build_problem
from src.repair import apply_disruption, rebuild_schedule, repair_schedule

RES = "results"
START = "2026-09-28"
TODAY = 4            # disruption happens on day index 4 of the 14-day plan (days 0-3 executed)


def scenario_defs(P, S, rng):
    """Return {name: (P2, affected_days)} - disruptions chosen from the actual schedule."""
    work_wd = (S[:, 5:10] >= 0).sum(1)
    top = [int(i) for i in np.argsort(-(work_wd + rng.random(len(work_wd))))]
    out = {}
    out["Single nurse absence"] = apply_disruption(P, absences=[(top[0], 5, 7)])
    out["Multiple absences"] = apply_disruption(P, absences=[(n, 5, 9) for n in top[:3]])
    out["High demand"] = apply_disruption(P, demand_delta={(d, s): 1 for d in range(6, 9)
                                                          for s in range(C.N_SHIFTS)})
    # stress test: sustained surge that pushes staffing close to the total capacity of the ward
    out["Stress: 6-day surge"] = apply_disruption(P, demand_delta={(d, s): 1 for d in range(6, 12)
                                                                  for s in range(C.N_SHIFTS)})
    return out


def main(n_seeds):
    os.makedirs(RES, exist_ok=True)
    data_gen.generate()
    print("1) Training XGBoost demand model ...")
    model, buf, dm_metrics = demand_model.train_and_evaluate()
    print(json.dumps(dm_metrics, indent=2))

    print("2) Forecasting demand for the planning window starting", START)
    forecast = demand_model.forecast(START, model=model, buffer=buf)
    P = build_problem(START, forecast)

    runs = []
    example = {}
    for seed in range(n_seeds):
        print(f"--- seed {seed} ---")
        rng = np.random.default_rng(1000 + seed)

        # ---- normal schedule: three methods ----
        N, D = P.n_nurses, P.n_days
        z = np.zeros((N, D), bool)
        naive = fix_and_fill(P, np.full((N, D), C.OFF), rng, z, balance=False)
        greedy = fix_and_fill(P, np.full((N, D), C.OFF), rng, z, jitter=0.0)
        S, info = run_ga(P, seed=seed)
        for name, sched, t in (("Greedy (first available)", naive, 0.0),
                               ("Greedy (load-balanced)", greedy, 0.0),
                               ("GA (proposed)", S, info["time"])):
            m = evaluate(P, sched)
            runs.append({"seed": seed, "group": "Normal schedule", "method": name, "time_s": t,
                         "disruption_pct": np.nan, "feasible": m["feasible"],
                         "violations": m["hard_violations"], "jain": m["jain_total_shifts"],
                         "std_night": m["std_night_shifts"], "std_weekend": m["std_weekend_shifts"],
                         "coverage_pct": m["coverage_pct"], "overstaff": m["overstaff"]})
        if seed == 0:
            example.update(P=P, S=S, hist=info["history"])
            convergence(info["history"], f"{RES}/fig_ga_convergence.png")
            schedule_heatmap(P, S, f"{RES}/fig_schedule_normal.png")
            df = pd.DataFrame(S, index=P.nurse_ids, columns=[str(d) for d in P.dates])
            df = df.replace({-1: "Off", 0: "M", 1: "E", 2: "N"})
            df.to_csv(f"{RES}/schedule_normal.csv")

        # ---- disruption scenarios ----
        for name, (P2, aff) in scenario_defs(P, S, rng).items():
            for method, fn in (("Repair (GA, proposed)", "repair_ga"),
                               ("Repair (greedy only)", "repair_greedy"),
                               ("Full re-plan (GA)", "rebuild")):
                if fn == "repair_ga":
                    R, inf = repair_schedule(P2, S, aff, TODAY, seed=seed)
                elif fn == "repair_greedy":
                    R, inf = repair_schedule(P2, S, aff, TODAY, seed=seed, use_ga=False)
                else:
                    R, inf = rebuild_schedule(P2, S, TODAY, seed=seed)
                m = evaluate(P2, R)
                dpct, changed = disruption(S, R)
                runs.append({"seed": seed, "group": name, "method": method, "time_s": inf["time"],
                             "disruption_pct": 100 * dpct, "feasible": m["feasible"],
                             "violations": m["hard_violations"], "jain": m["jain_total_shifts"],
                             "std_night": m["std_night_shifts"], "std_weekend": m["std_weekend_shifts"],
                             "coverage_pct": m["coverage_pct"], "overstaff": m["overstaff"]})
                if seed == 0 and name == "Single nurse absence" and fn == "repair_ga":
                    schedule_heatmap(P2, R, f"{RES}/fig_schedule_repaired.png",
                                     "Repaired roster (single absence)", highlight=(R != S))
        pd.DataFrame(runs).to_csv(f"{RES}/scenario_runs.csv", index=False)

    df = pd.DataFrame(runs)
    df["feasible_pct"] = 100 * df["feasible"]
    order = ["Normal schedule", "Single nurse absence", "Multiple absences", "High demand",
             "Stress: 6-day surge"]
    summ = (df.groupby(["group", "method"], sort=False)
              .agg(feasibility_pct=("feasible_pct", "mean"), fairness_jain=("jain", "mean"),
                   std_night=("std_night", "mean"), std_weekend=("std_weekend", "mean"),
                   coverage_pct=("coverage_pct", "mean"), time_s=("time_s", "mean"),
                   disruption_pct=("disruption_pct", "mean"), n_runs=("seed", "count"))
              .round(3).reset_index())
    summ["group"] = pd.Categorical(summ["group"], order, ordered=True)
    summ = summ.sort_values(["group"], kind="stable")
    summ.to_csv(f"{RES}/summary_table.csv", index=False)
    print("\n=== SUMMARY (mean over", n_seeds, "seeds) ===")
    print(summ.to_string(index=False))

    # comparison figures
    dis = df[df.group != "Normal schedule"]
    labels = order[1:]
    grouped_bars(labels, {m: [dis[(dis.group == g) & (dis.method == m)].disruption_pct.mean()
                              for g in labels] for m in dis.method.unique()},
                 "Changed assignments (%)", "Schedule disruption after a disruption", f"{RES}/fig_disruption.png")
    grouped_bars(labels, {m: [dis[(dis.group == g) & (dis.method == m)].time_s.mean()
                              for g in labels] for m in dis.method.unique()},
                 "Seconds", "Time to produce the repaired / new schedule", f"{RES}/fig_repair_time.png")
    nrm = df[df.group == "Normal schedule"]
    grouped_bars(["Jain (shifts)", "Std nights", "Std weekends"],
                 {m: [nrm[nrm.method == m].jain.mean(), nrm[nrm.method == m].std_night.mean(),
                      nrm[nrm.method == m].std_weekend.mean()] for m in nrm.method.unique()},
                 "value", "Fairness of the normal schedule (Jain: higher better, std: lower better)",
                 f"{RES}/fig_fairness.png")
    print("\nFigures and tables saved in ./results  ->  use them for Slides 10-12.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=5)
    main(ap.parse_args().seeds)
