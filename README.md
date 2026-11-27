# Rolling-Horizon Nurse Rostering with Fairness, Demand-Uncertainty and Repairable Schedules

## Project Overview

In 24/7 acute healthcare operations, clinical staffing must satisfy stringent ergonomic, legal, and operational constraints while ensuring fair distribution of unpopular shifts, accommodating fluctuating patient demand, and responding dynamically to short-notice disruptions (e.g., nurse illness, patient surges).

This project implements a complete, mathematically exact, and resilient nurse rostering system powered by **Google OR-Tools CP-SAT (Constraint Programming - Satisfiability)**. The architecture features rolling-horizon planning, multi-objective fairness optimization (Jain's Fairness Index and variance minimization), scenario-based demand uncertainty management, localized schedule repair with disruption minimization, a **Flask REST API**, and a **React + Vite** web interface alongside a **Streamlit** dashboard.

---

## Key Project Objectives

1. **Strict Feasibility**: Guarantee zero hard constraint violations across shift coverage, nurse availability, ICU qualifications, rest intervals, maximum consecutive days, and weekly working limits.
2. **Multi-Faceted Fairness**: Minimize workload variance across nurses, equitably allocate night duties and weekend shifts, and honor individual shift preferences.
3. **Scenario-Based Demand Uncertainty**: Handle operational census fluctuations via robust scenario modeling (Low, Normal, High demand) without relying on opaque black-box machine learning.
4. **Resilient Localized Repair**: When disruptions occur, repair only the affected spatiotemporal window using CP-SAT with disruption penalties rather than regenerating the entire schedule.
5. **Rigorous Independent Evaluation**: Automatically audit schedules with an independent validation engine and measure coverage, fairness, stability, and runtime.

---

## System Architecture

```
Nurse Registry & Qualifications
- Availability by day & leave
- ICU qualifications
- Shift preferences
- Labor limits (weekly & consecutive)
           │
           ▼
Demand Profiles (Scenario-Based)
- Low (electives paused)
- Normal (baseline 80-85% occupancy)
- High (surge / overflow)
           │
           ▼
CP-SAT Optimization Model
 ┌──────────────────────────────────────────────┐
 │ HARD CONSTRAINTS (Enforced Absolutely)       │
 │ • One shift per nurse per day                │
 │ • Staffing coverage by shift                 │
 │ • Nurse availability and approved leave      │
 │ • ICU / Skill eligibility per shift          │
 │ • Mandatory rest (forbidden transitions)     │
 │ • Maximum consecutive working days (<= 5)    │
 │ • Weekly working limits (<= 5 shifts/7 days) │
 │ • Frozen past assignments                    │
 └──────────────────────────────────────────────┘
                        +
 ┌──────────────────────────────────────────────┐
 │ SOFT CONSTRAINTS (Weighted Objective)        │
 │ • Workload fairness (target deviation)       │
 │ • Night shift equity                         │
 │ • Weekend duty balance                       │
 │ • Individual nurse preference satisfaction   │
 │ • Overstaffing minimization                  │
 │ • Repair disruption penalties                │
 └──────────────────────────────────────────────┘
           │
           ▼
Google OR-Tools CP-SAT Solver (Parallel Search)
           │
           ▼
Independent Hard Constraint Validator (`validate_schedule`)
           │
           ▼
Operational Disruption Monitor
(Absences, Emergency Surges)
           │
           ▼
Localized CP-SAT Repair Engine
(Expanding margin search, disruption minimization)
           │
           ▼
Interactive Web Applications
 ├── Flask REST API (`backend_api.py`) + React / Vite Frontend (`frontend/`)
 └── Streamlit Dashboard (`app.py`, 5 Tabs)
```

---

## Why Google OR-Tools CP-SAT?

Unlike heuristic approaches (such as Genetic Algorithms or Simulated Annealing) which struggle with tight combinatorial constraints and provide no proof of optimality or infeasibility, **Google OR-Tools CP-SAT**:
- Guarantees satisfaction of hard constraints (0 violations).
- Employs advanced Lazy Clause Generation, Conflict-Driven Clause Learning (CDCL), and integer presolving.
- Delivers mathematically provable optimal or bounded solutions within seconds on standard laptop CPUs.
- Natively supports multi-objective linear terms and absolute value deviations (`AddAbsEquality`).

---

## Mathematical Formulation

### 1. Decision Variables

- Binary shift assignment:
  $$\forall n \in \{1 \dots N\}, \; d \in \{1 \dots D\}, \; s \in \{0, 1, 2\}: \quad x[n, d, s] \in \{0, 1\}$$
  where $x[n, d, s] = 1$ if nurse $n$ works shift $s$ (Morning, Evening, or Night) on day $d$; $0$ otherwise.

- Daily working indicator:
  $$\forall n, d: \quad w[n, d] = \sum_{s=0}^2 x[n, d, s] \in \{0, 1\}$$

- Localized repair change indicator:
  $$\forall n, d: \quad \text{change}[n, d] \in \{0, 1\}$$
  equal to $1$ if the repaired shift differs from the reference roster.

---

### 2. Hard Constraints

1. **One Shift Per Nurse Per Day**:
   $$\sum_{s=0}^2 x[n, d, s] \le 1 \quad \forall n, d$$

2. **Staffing Coverage**:
   $$\sum_{n=1}^N x[n, d, s] \ge \text{demand}[d, s] \quad \forall d \ge \text{start\_day}, \; \forall s$$

3. **Nurse Availability & Approved Leave**:
   $$\text{If } \text{avail}[n, d] = 0 \implies \sum_{s=0}^2 x[n, d, s] = 0$$

4. **Skill Eligibility (ICU Coverage)**:
   $$\sum_{n \in \text{Skilled}} x[n, d, s] \ge \text{skill\_req}[d, s] \quad \forall d \ge \text{start\_day}, \; \forall s$$

5. **Mandatory Rest Between Shifts**:
   Prevents quick returns without mandatory circadian rest (e.g., Night followed by Morning):
   $$x[n, d, \text{Night}] + x[n, d+1, \text{Morning}] \le 1 \quad \forall n, d$$
   $$x[n, d, \text{Evening}] + x[n, d+1, \text{Morning}] \le 1 \quad \forall n, d$$
   $$x[n, d, \text{Night}] + x[n, d+1, \text{Evening}] \le 1 \quad \forall n, d$$

6. **Maximum Consecutive Working Days**:
   For any sliding window of length $\text{max\_consec} + 1 = 6$ days:
   $$\sum_{k=0}^5 w[n, d+k] \le 5 \quad \forall n, \; \forall d \in [0, D-6]$$

7. **Weekly Working Limit**:
   In any rolling 7-day period:
   $$\sum_{k=0}^6 w[n, d+k] \le \text{max\_weekly}[n] \quad \forall n, \; \forall d \in [0, D-7]$$

8. **Past Assignments Frozen (Rolling Horizon)**:
   $$\forall d < \text{today}: \quad x[n, d, s] = \text{reference\_schedule}[n, d, s]$$

---

### 3. Soft Constraints & Multi-Objective Function

The objective function minimizes a weighted linear penalty combination configured in `config.py`:

$$\min \quad W_{\text{workload}} \sum_{n} |\text{total\_shifts}_n - T_n| + W_{\text{night}} \sum_{n} |\text{nights}_n - T_{\text{night}}| + W_{\text{weekend}} \sum_{n} |\text{weekends}_n - T_{\text{wknd}}| + W_{\text{pref}} \sum \text{penalties} + W_{\text{over}} \sum \text{overstaff} + W_{\text{disrupt}} \sum \text{change}_{n, d}$$

Configured Weights (`config.py`):
```python
WEIGHT_WORKLOAD   = 10   # Equal total shift distribution
WEIGHT_NIGHT      = 8    # Night shift balance
WEIGHT_WEEKEND    = 5    # Weekend shift balance
WEIGHT_PREFERENCE = 3    # Nurse satisfaction
WEIGHT_OVERSTAFF  = 2    # Prevent unnecessary hospital labor costs
WEIGHT_DISRUPTION = 20   # Strongly favor stability during repair
```

---

## Fairness Evaluation: Jain's Fairness Index

Schedule fairness is assessed using **Jain's Fairness Index ($J$)**:
$$J = \frac{\left(\sum_{i=1}^n x_i\right)^2}{n \sum_{i=1}^n x_i^2}$$

- $J = 1.0$ indicates perfect equality across all nurses.
- In experiments, the CP-SAT model achieves $J = 0.9989$ on Normal demand with standard deviation of only $0.20$ shifts across the entire 14-day horizon.

---

## Localized Schedule Repair Architecture

When a nurse absence occurs or demand surges during execution:
1. Past days ($d < \text{today}$) remain strictly frozen.
2. An initial localized temporal window $[d_{\min} - 2, d_{\max} + 2]$ is established.
3. Unaffected assignments outside this window remain frozen.
4. The CP-SAT repair model solves with high disruption penalties (`WEIGHT_DISRUPTION = 20`).
5. If the localized window is constrained, the margin dynamically expands ($\pm 2 \to \pm 3 \to \pm 4 \dots$).
6. Full future re-planning is used strictly as a fallback.

**Advantage**: Localized repair replaces only the necessary shifts (typically 1.4% disruption) and solves in ~0.11 seconds, preserving the published roster for other nurses.

---

## Project Directory Structure

```
nurse_rostering_cpsat/
├── config.py                     # Central configuration & objective weights
├── requirements.txt              # Python dependencies
├── README.md                     # Comprehensive technical documentation
├── HOW_TO_RUN.txt                # Quick-start guide for Flask + React stack
├── backend_api.py                # Flask REST API wrapping core CP-SAT modules
├── app.py                        # Streamlit 5-tab web dashboard
├── data/
│   ├── nurses.csv                # 24 nurses with skills, max weekly, consecutive limits
│   ├── demand.csv                # Low, Normal, High scenario demand tables
│   ├── demand_history.csv        # Historical demand data
│   ├── preferences.csv           # Stated nurse preferences & day-off requests
│   └── leave.csv                 # Pre-scheduled leaves
├── core/
│   ├── __init__.py
│   ├── data_loader.py            # Data parsing and problem abstraction
│   ├── cpsat_model.py            # CP-SAT variable and model builder
│   ├── constraints.py            # All 8 hard constraints
│   ├── objective.py              # Multi-objective soft constraints
│   ├── solver.py                 # Solver execution and telemetry extraction
│   ├── validator.py              # Independent schedule validation engine
│   ├── metrics.py                # Jain index, std dev, coverage, disruption
│   ├── repair.py                 # Localized schedule repair engine
│   └── rolling_horizon.py        # Rolling-horizon lifecycle manager
├── frontend/                     # React + Vite + Tailwind + Recharts web UI
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── api.js                # Axios API client
│       ├── context/AppContext.jsx
│       ├── components/           # Sidebar, ScheduleGrid, shared UI
│       └── pages/                # Dashboard, Roster, Fairness, Disruption, Benchmark
├── scenarios/
│   ├── __init__.py
│   ├── demand_scenarios.py       # Low, Normal, High scenario definitions
│   └── disruption_scenarios.py   # Absence and surge scenario injectors
├── visualization/
│   ├── __init__.py
│   ├── schedule_plot.py          # Interactive Plotly heatmaps & tables
│   ├── fairness_plot.py          # Workload, night, and weekend distribution charts
│   └── comparison_plot.py        # Scenario and repair comparison plots
├── experiments/
│   ├── __init__.py
│   ├── run_normal.py             # Experiment A: Baseline Normal Demand
│   ├── run_demand_scenarios.py   # Experiments B & C: Demand Uncertainty
│   └── run_repair_experiments.py # Experiments D, E, F: Disruption & Repair
├── results/                      # Saved experiment metrics, schedules, and figures
├── tests/
│   ├── __init__.py
│   ├── test_constraints.py       # Tests 1-7: All hard constraints verified
│   ├── test_solver.py            # Test 8: Solvability and zero violations
│   ├── test_fairness.py          # Test 14: Mathematical accuracy of Jain index
│   ├── test_repair.py            # Tests 9-13: Frozen past, localized repair, minimal disruption
│   └── test_rolling_horizon.py   # Multi-period rolling execution
└── legacy/                       # Isolated legacy GA and XGBoost files (archived)
```

---

## Installation & Execution

### 1. Install Dependencies
```bash
# Python core & solver dependencies
pip install -r requirements.txt

# Additional packages for the Flask REST API
pip install flask flask-cors

# Frontend dependencies (Node.js 18+)
cd frontend
npm install
cd ..
```

### 2. Launch the React + Flask Web Application (Recommended)
Run the Flask backend and Vite dev server in two separate terminals:

**Terminal 1 — Flask Backend (`http://localhost:5000`):**
```bash
python backend_api.py
```

**Terminal 2 — React Frontend (`http://localhost:5173`):**
```bash
cd frontend
npm run dev
```
Open [http://localhost:5173](http://localhost:5173) in your browser. Vite proxies `/api/*` requests to Flask on port `5000`.

### 3. Run Comprehensive Unit Tests
```bash
pytest -v tests
```
*Executes all tests covering the mandatory validation criteria.*

### 4. Run Benchmark Experiments
```bash
# Experiment A: Normal Demand Baseline
python experiments/run_normal.py

# Experiments B & C: Low and High Demand Uncertainty Scenarios
python experiments/run_demand_scenarios.py

# Experiments D, E, F & Baseline Comparison: Static vs Localized Repair
python experiments/run_repair_experiments.py
```

### 5. Launch Streamlit Web Application (Alternative UI)
```bash
python -m streamlit run app.py
```
Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## React Web Application & REST API

### Frontend Pages
- **Dashboard (`/`)**: Scenario setup, demand matrix overview, and nurse registry.
- **Generate Roster (`/roster`)**: Run the CP-SAT solver, inspect `OPTIMAL` status & coverage metrics, and view the interactive schedule grid.
- **Fairness (`/fairness`)**: Jain's Fairness Index, workload, night-shift, and weekend distribution charts.
- **Disruption (`/disruption`)**: Simulate nurse absences or demand surges and run localized CP-SAT schedule repair vs. full rebuild.
- **Benchmark (`/benchmark`)**: Side-by-side comparison across Low, Normal, and High demand scenarios.

### Flask API Endpoints (`backend_api.py`)
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Backend health check |
| `GET` | `/api/scenarios` | List available demand scenarios |
| `GET` | `/api/config` | Solver weights & default configuration |
| `POST` | `/api/problem` | Load a rostering problem into the session |
| `POST` | `/api/solve` | Run the CP-SAT solver |
| `GET` | `/api/schedule` | Retrieve the current schedule |
| `POST` | `/api/repair` | Apply disruption & execute localized repair |
| `POST` | `/api/benchmark` | Run multi-scenario benchmark |
| `GET` | `/api/nurses` | List nurses in the active session |

---

## Streamlit Application Features

- **Tab 1: Input & Demand**: View active nurse registry, qualifications, leave days, and the selected demand matrix.
- **Tab 2: Generate Roster**: 1-click CP-SAT solver with status badge (`OPTIMAL`), coverage metrics, and interactive shift heatmap.
- **Tab 3: Fairness & Metrics**: Real-time charts of workload, night-shift, and weekend-shift distributions alongside `validate_schedule` audit logs.
- **Tab 4: Disruption & Repair**: Interactive disruption simulator (nurse absence / demand surge), localized repair engine with visual changed-assignment highlights (🔄), and baseline comparison against full re-planning.
- **Tab 5: Scenario Comparison**: Side-by-side benchmark comparing Low, Normal, and High demand environments.
