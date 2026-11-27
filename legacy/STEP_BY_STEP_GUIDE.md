# Step-by-step guide (from "nothing implemented" to a defensible Review-2)

Rule for the whole review: **only claim what you have run.** Everything below is implemented in this
zip, but you must run it yourself, understand it, and be able to explain your part.

## Step 0 - Set up (15 min)
Install Python 3.10+, create a venv, `pip install -r requirements.txt`, run `python -m pytest -q`
(9 tests should pass). Put the folder on GitHub.

## Step 1 - Understand the problem representation (read `config.py`, `problem.py`)
- Schedule = matrix (nurse x day) with Off/M/E/N. One shift per nurse per day is guaranteed.
- Hard constraints (must hold) vs soft objectives (as good as possible). This is Slide 2.
- Be able to explain every constant in `config.py` and why it is there.

## Step 2 - Data (`data_gen.py`) -> Slide 5
Run `python -m src.data_gen`. You get nurses.csv, demand_history.csv, leave.csv.
State clearly that it is synthetic (census -> nurses required, weekly + winter pattern + random surges).
Optional upgrade: the INRC-II (International Nurse Rostering Competition II) benchmark is a
rolling-horizon rostering benchmark - check its format and write a small loader if time permits.

## Step 3 - Demand prediction (`demand_model.py`) -> Slides 4, 5, 11
Run `python -m src.demand_model`. Explain: time-based split (no leakage), features known 14 days ahead,
naive baseline, and the safety buffer (quantile of validation residuals) for demand uncertainty.
Report the real numbers honestly (see "Honest findings" below).

## Step 4 - Constraint validator (`constraints.py`) -> Slide 8 (unit test target)
`violations()` counts each hard-constraint breach; `can_assign()` checks a single move.

## Step 5 - Fitness (`fitness.py`) -> Slide 6
Hard violations x1000 dominate; then std of workload, nights, weekends; overstaff; disruption.
All weights are in `config.py` - try changing them and observe the effect (good defence material).

## Step 6 - Genetic algorithm (`operators.py`, `ga.py`) -> Slide 6
Initial population by randomised greedy, tournament selection, day-block crossover, swap/re-assign
mutation, then `fix_and_fill` (constraint repair). Plot convergence (`results/fig_ga_convergence.png`).

## Step 7 - Repair (`repair.py`) -> Slide 7
Freeze the past, free only the affected days (+/- margin), seed the GA with a greedy repair, penalise
changes. If the small window cannot restore feasibility it widens step by step and finally falls back
to a full re-plan (reported in `info["fallback_full_replan"]`).

## Step 8 - Experiments (`run_pipeline.py`) -> Slides 9, 10, 11
`python run_pipeline.py` (5 seeds). Take the table from `results/summary_table.csv` for Slide 10 and the
PNGs for Slides 10-12. Change nothing by hand; if you retune, re-run and use the new numbers.

## Step 9 - Web interface (`app.py`) -> Slide 12
`streamlit run app.py`. Take screenshots: (1) demand forecast tab, (2) generated roster + metrics,
(3) repair with red-outlined changed cells + disruption %.

## Step 10 - Tests (`tests/`) -> Slide 8
Show `pytest` output as a screenshot. Add a test for anything you extend.

## Step 11 - Fill the PPT (what to change in your draft)
- Slide 3: keep the trade-off table; add one line "Measured: greedy baseline infeasible in 5/5 runs;
  GA feasible in 5/5" (from summary_table.csv).
- Slide 4-7: keep architecture/GA/repair diagrams (they now match real files); add file names.
- Slide 8: paste the pytest screenshot; list the 9 tests.
- Slide 10: replace XX with `summary_table.csv` values; write "synthetic data, 5 seeds".
- Slide 12: real screenshots. Slide 13: only real proof (no fabricated submission).
- Slide 14: risks - add "no real hospital data yet; results are on synthetic data".

## Suggested split for the 4-member team (individual defence)
1. Data + XGBoost demand model  2. Constraints + fitness + metrics  3. GA + operators
4. Repair + web UI + experiments.  Each person must be able to run, modify and explain their files.

## Honest findings from my run (synthetic data, 5 seeds; re-run to reproduce - times depend on your PC)
- XGBoost vs naive (value 14 days ago), held-out last 20%: **RMSE 0.384 vs 0.428 (XGBoost better)** but
  **MAE 0.269 vs 0.184 (naive better)**. Do not claim XGBoost "clearly beats" the baseline; say demand is
  simple and seasonal on synthetic data, and the model's main use here is the forecast over the window
  plus a quantified safety buffer.
- Normal schedule: first-available greedy is infeasible (5/5 runs), load-balanced greedy is feasible and
  already very fair in total shifts (Jain 0.999); the GA's advantage is night-shift fairness
  (std 0.58 vs 1.11) at similar weekend fairness, and slightly lower Jain (0.997). Say exactly this.
- Repair, single absence: 2.3% of assignments changed vs 85% for a full re-plan; 1.2 s vs 5.2 s.
- Multiple absences: GA repair 100% feasible (27.8% disruption); greedy-only repair 0% feasible.
- High demand (+1 on all shifts, 3 days): GA repair 100% feasible, 7.7% disruption vs 86% full re-plan.
- Stress test (6-day surge, ward nearly at capacity): repair must fall back to a full re-plan
  (85.7% disruption). This is a limitation - mention it as future work (smarter local search / MILP).

## Ideas to extend if you have time
Employee preferences, real data / INRC-II loader, per-nurse contract hours, weekend-pair rules,
quantile-regression XGBoost for direct uncertainty, and a MILP/CP-SAT comparison for Slide 3.
