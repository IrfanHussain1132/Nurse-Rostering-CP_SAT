"""Streamlit Web Application: Rolling-Horizon Nurse Rostering System.
Powered exclusively by Google OR-Tools CP-SAT.
"""
import streamlit as st
import numpy as np
import pandas as pd
import time

from config import (
    OFF, MORNING, EVENING, NIGHT, N_SHIFTS,
    SHIFT_NAMES, SHIFT_COLORS,
    DEFAULT_HORIZON_DAYS, DEFAULT_MAX_CONSECUTIVE_DAYS, DEFAULT_MAX_WEEKLY_SHIFTS,
    WEIGHT_WORKLOAD, WEIGHT_NIGHT, WEIGHT_WEEKEND, WEIGHT_PREFERENCE,
    WEIGHT_OVERSTAFF, WEIGHT_DISRUPTION
)
from core.data_loader import load_problem, RosteringProblem
from core.solver import solve_roster, CPSATSolverResult
from core.validator import validate_schedule
from core.metrics import calculate_metrics
from core.repair import repair_schedule, rebuild_schedule, apply_disruptions
from scenarios.demand_scenarios import get_available_demand_scenarios, get_demand_scenario
from visualization.schedule_plot import create_schedule_heatmap, format_schedule_dataframe
from visualization.fairness_plot import (
    plot_workload_distribution,
    plot_night_shift_distribution,
    plot_weekend_shift_distribution
)
from visualization.comparison_plot import (
    plot_scenario_comparison,
    plot_repair_comparison_summary
)

# Page configuration
st.set_page_config(
    page_title="Nurse Rostering CP-SAT System",
    page_icon="🏥",
    layout="wide"
)

# Header
st.title("🏥 Rolling-Horizon Nurse Rostering System")
st.markdown(
    "**Optimization Engine:** `Google OR-Tools CP-SAT` &nbsp;|&nbsp; "
    "**Methodology:** Exact Constraint Programming + Multi-Objective Fairness + Localized Schedule Repair"
)
st.divider()

# Sidebar: Configuration & Controls
with st.sidebar:
    st.header("⚙️ Solver & Horizon Settings")
    scenario_choice = st.selectbox(
        "Demand Uncertainty Scenario",
        options=get_available_demand_scenarios(),
        index=0,
        help="Select the operational patient census scenario for scheduling."
    )
    horizon_days = st.slider("Planning Horizon (Days)", min_value=7, max_value=28, value=DEFAULT_HORIZON_DAYS, step=7)
    time_limit = st.slider("CP-SAT Time Limit (s)", min_value=5, max_value=60, value=25, step=5)
    
    st.markdown("---")
    st.markdown("### ⚖️ Multi-Objective Weights")
    st.caption("Configurable soft constraint penalties:")
    st.text(f"• Workload Balance: {WEIGHT_WORKLOAD}")
    st.text(f"• Night Equity:     {WEIGHT_NIGHT}")
    st.text(f"• Weekend Equity:   {WEIGHT_WEEKEND}")
    st.text(f"• Preferences:      {WEIGHT_PREFERENCE}")
    st.text(f"• Overstaffing:     {WEIGHT_OVERSTAFF}")
    st.text(f"• Disruption Cost:  {WEIGHT_DISRUPTION}")

# Initialize session state cache
if "current_scenario" not in st.session_state or st.session_state["current_scenario"] != scenario_choice:
    st.session_state["problem"] = load_problem(scenario=scenario_choice, num_days=horizon_days)
    st.session_state["current_scenario"] = scenario_choice
    st.session_state["schedule"] = None
    st.session_state["metrics"] = None
    st.session_state["repaired_schedule"] = None
    st.session_state["repair_metrics"] = None

problem: RosteringProblem = st.session_state["problem"]

# Tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📋 1. Input & Demand",
    "📅 2. Generate Roster",
    "📊 3. Fairness & Metrics",
    "🔧 4. Disruption & Repair",
    "📈 5. Scenario Comparison"
])

# ------------------------------------------------------------------------------
# TAB 1: Input & Demand
# ------------------------------------------------------------------------------
with tab1:
    st.subheader("Hospital Staffing & Demand Overview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Active Nurses", problem.num_nurses)
    c2.metric("Planning Days", problem.num_days)
    c3.metric("ICU-Skilled Nurses", int(np.sum(problem.skilled)))
    c4.metric("Demand Scenario", problem.scenario_name)

    st.markdown("#### Staffing Requirements per Shift (Demand Matrix)")
    demand_df = pd.DataFrame(
        problem.demand,
        index=[f"Day {d} ({'Weekend' if problem.weekend[d] else 'Weekday'})" for d in range(problem.num_days)],
        columns=["Morning (M)", "Evening (E)", "Night (N)"]
    )
    demand_df["Total Daily Staff"] = demand_df.sum(axis=1)
    st.dataframe(demand_df, use_container_width=True)

    with st.expander("🩺 Nurse Roster Registry & Qualifications"):
        nurse_df = pd.DataFrame([
            {
                "Nurse ID": n.nurse_id,
                "Name": n.name,
                "Skills": ", ".join(n.skills),
                "ICU Qualified": "Yes" if n.is_skilled else "No",
                "Max Weekly": n.max_weekly_shifts,
                "Max Consec Days": n.max_consecutive_days,
                "Leave Days": [d for d in range(problem.num_days) if not problem.avail[i, d]]
            }
            for i, n in enumerate(problem.nurses)
        ])
        st.dataframe(nurse_df, use_container_width=True)

# ------------------------------------------------------------------------------
# TAB 2: Generate Roster
# ------------------------------------------------------------------------------
with tab2:
    st.subheader("CP-SAT Exact Schedule Optimization")
    st.write(
        "Click below to execute Google OR-Tools CP-SAT. The solver mathematically enforces all hard constraints "
        "and optimizes the multi-objective fairness function."
    )

    col_btn, col_status = st.columns([1, 3])
    if col_btn.button("🚀 Generate CP-SAT Roster", type="primary", use_container_width=True):
        with st.spinner("Solving CP-SAT constraint satisfaction & optimization model..."):
            res = solve_roster(problem=problem, time_limit=float(time_limit))
            if res.is_feasible:
                st.session_state["schedule"] = res.schedule
                st.session_state["solver_result"] = res
                st.session_state["metrics"] = calculate_metrics(
                    problem=problem,
                    schedule=res.schedule,
                    solver_time=res.solve_time,
                    objective_value=res.objective_value
                )
                st.success(f"CP-SAT Solution found in {res.solve_time:.2f} seconds! Status: **{res.status}**")
            else:
                st.error(f"Solver returned status: {res.status}. No feasible schedule could satisfy all constraints.")

    if st.session_state.get("schedule") is not None:
        sched = st.session_state["schedule"]
        m = st.session_state["metrics"]
        res = st.session_state["solver_result"]

        # Status Badges
        col_m1, col_m2, col_m3, col_m4, col_m5 = st.columns(5)
        col_m1.metric("Solver Status", res.status)
        col_m2.metric("Hard Violations", m["hard_violations"])
        col_m3.metric("Coverage", f"{m['coverage_pct']:.1f}%")
        col_m4.metric("Jain Fairness", f"{m['jain_fairness_index']:.4f}")
        col_m5.metric("Solve Time", f"{res.solve_time:.2f}s")

        # Interactive Schedule Heatmap
        st.markdown("#### Interactive Shift Assignment Matrix")
        fig_heat = create_schedule_heatmap(problem, sched, title=f"CP-SAT Roster - Scenario: {problem.scenario_name}")
        st.plotly_chart(fig_heat, use_container_width=True)

        # Tabular View
        with st.expander("📄 View Schedule Table"):
            st.dataframe(format_schedule_dataframe(problem, sched), use_container_width=True)
    else:
        st.info("Click 'Generate CP-SAT Roster' to solve the schedule.")

# ------------------------------------------------------------------------------
# TAB 3: Fairness & Metrics
# ------------------------------------------------------------------------------
with tab3:
    st.subheader("Fairness, Equity & Quality Metrics")
    if st.session_state.get("schedule") is None:
        st.info("Please generate a roster first in Tab 2.")
    else:
        sched = st.session_state["schedule"]
        m = st.session_state["metrics"]

        # Summary KPIs
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Jain's Fairness Index", f"{m['jain_fairness_index']:.4f}", help="1.0 represents perfect equality.")
        k2.metric("Workload Std. Dev.", f"{m['std_total_shifts']:.2f} shifts")
        k3.metric("Night-Shift Std. Dev.", f"{m['std_night_shifts']:.2f} shifts")
        k4.metric("Weekend-Shift Std. Dev.", f"{m['std_weekend_shifts']:.2f} shifts")

        st.divider()
        col_p1, col_p2 = st.columns(2)
        with col_p1:
            st.plotly_chart(plot_workload_distribution(problem, sched), use_container_width=True)
        with col_p2:
            st.plotly_chart(plot_night_shift_distribution(problem, sched), use_container_width=True)

        st.plotly_chart(plot_weekend_shift_distribution(problem, sched), use_container_width=True)

        # Constraint Validation Breakdown
        with st.expander("🔍 Independent Hard Constraint Verification (validate_schedule)"):
            st.json(m["violation_details"])
            if m["hard_violations"] == 0:
                st.success("✅ Zero hard constraint violations verified! The schedule is strictly feasible.")
            else:
                st.error("❌ Schedule contains hard constraint violations!")

# ------------------------------------------------------------------------------
# TAB 4: Disruption & Repair
# ------------------------------------------------------------------------------
with tab4:
    st.subheader("Localized Schedule Repair vs Full Re-plan")
    st.write(
        "Simulate operational disruptions (e.g. sick leave, demand surge) and observe how "
        "**Localized CP-SAT Repair** patches the schedule within a minimal localized window while "
        "preserving stability and minimizing disruption to unaffected nurses."
    )

    if st.session_state.get("schedule") is None:
        st.warning("Generate an initial roster in Tab 2 first.")
    else:
        orig_sched = st.session_state["schedule"]
        c_dis1, c_dis2, c_dis3, c_dis4 = st.columns(4)
        
        # Disruption Inputs
        disrupt_type = c_dis1.selectbox(
            "Disruption Type",
            ["Single Nurse Absence", "Multiple Nurse Absences", "Demand Surge"]
        )
        today_op = c_dis2.number_input("Operational Current Day (Days before are frozen)", 0, problem.num_days - 2, 4)

        affected_nurse = None
        absence_days = []
        demand_surge = []

        if disrupt_type == "Single Nurse Absence":
            affected_nurse = c_dis3.selectbox("Absent Nurse", problem.nurse_ids, index=4)
            absence_day = c_dis4.number_input("Absence Day", int(today_op), problem.num_days - 1, int(today_op) + 3)
            absence_days = [(problem.nurse_ids.index(affected_nurse), int(absence_day), int(absence_day))]
        elif disrupt_type == "Multiple Nurse Absences":
            c_dis3.text("Nurses: N03 & N10")
            n3_idx = problem.nurse_ids.index("N03")
            n10_idx = problem.nurse_ids.index("N10")
            absence_days = [(n3_idx, int(today_op) + 2, int(today_op) + 3), (n10_idx, int(today_op) + 3, int(today_op) + 3)]
        else:
            surge_day = c_dis3.number_input("Surge Day", int(today_op), problem.num_days - 1, int(today_op) + 2)
            demand_surge = [(int(surge_day), MORNING, 2), (int(surge_day), EVENING, 1)]

        col_rep_btn, col_comp_check = st.columns([1, 2])
        run_full_comp = col_comp_check.checkbox("Also execute Static CP-SAT (Full Re-plan) for comparison", value=True)

        if col_rep_btn.button("🛠️ Repair Schedule", type="primary", use_container_width=True):
            with st.spinner("Applying disruption and running localized CP-SAT repair..."):
                P_dis, affected_days = apply_disruptions(
                    problem=problem,
                    absences=absence_days,
                    demand_deltas=demand_surge
                )

                repaired_sched, repair_meta = repair_schedule(
                    problem=P_dis,
                    reference_schedule=orig_sched,
                    affected_days=affected_days,
                    today=int(today_op)
                )

                repair_metrics = calculate_metrics(
                    problem=P_dis,
                    schedule=repaired_sched,
                    reference_schedule=orig_sched,
                    solver_time=repair_meta["time"]
                )

                st.session_state["repaired_problem"] = P_dis
                st.session_state["repaired_schedule"] = repaired_sched
                st.session_state["repair_meta"] = repair_meta
                st.session_state["repair_metrics"] = repair_metrics

                if run_full_comp:
                    rebuild_sched, rebuild_meta = rebuild_schedule(
                        problem=P_dis,
                        reference_schedule=orig_sched,
                        today=int(today_op)
                    )
                    st.session_state["static_rebuild_meta"] = rebuild_meta

        if st.session_state.get("repaired_schedule") is not None:
            r_sched = st.session_state["repaired_schedule"]
            r_meta = st.session_state["repair_meta"]
            r_m = st.session_state["repair_metrics"]
            P_dis = st.session_state["repaired_problem"]

            # Display Repair Metrics
            r1, r2, r3, r4 = st.columns(4)
            r1.metric("Changed Assignments", f"{r_m['changed_assignments']} shifts", delta=f"{r_m['disruption_pct']:.1f}% disruption", delta_color="inverse")
            r2.metric("Repair Solve Time", f"{r_meta['time']:.2f}s")
            r3.metric("Window Used", f"Margin: ±{r_meta.get('margin_used', 'N/A')} days")
            r4.metric("Hard Violations", r_m["hard_violations"])

            if "static_rebuild_meta" in st.session_state:
                s_meta = st.session_state["static_rebuild_meta"]
                st.plotly_chart(plot_repair_comparison_summary(s_meta, r_meta), use_container_width=True)

            # Changed assignments mask
            changed_mask = (r_sched != orig_sched)
            st.markdown("#### Repaired Roster (Changed assignments marked with 🔄)")
            fig_rep = create_schedule_heatmap(
                P_dis, r_sched,
                title="Repaired Schedule Heatmap (Preserved assignments vs Patched)",
                changed_mask=changed_mask
            )
            st.plotly_chart(fig_rep, use_container_width=True)

# ------------------------------------------------------------------------------
# TAB 5: Scenario Comparison
# ------------------------------------------------------------------------------
with tab5:
    st.subheader("Demand Uncertainty: Low vs Normal vs High Scenarios")
    st.write(
        "Evaluate schedule performance, fairness, and computational effort across varying demand environments "
        "without using machine learning."
    )

    if st.button("📊 Run Multi-Scenario Benchmark", type="primary"):
        scenarios_to_run = ["Low", "Normal", "High"]
        comparison_results = {}
        progress_bar = st.progress(0)

        for idx, sc_name in enumerate(scenarios_to_run):
            p_sc = load_problem(scenario=sc_name, num_days=horizon_days)
            res_sc = solve_roster(p_sc, time_limit=15.0)
            if res_sc.is_feasible:
                m_sc = calculate_metrics(p_sc, res_sc.schedule, solver_time=res_sc.solve_time, objective_value=res_sc.objective_value)
                comparison_results[sc_name] = m_sc
            progress_bar.progress((idx + 1) / len(scenarios_to_run))

        st.session_state["scenario_comparison_results"] = comparison_results

    if "scenario_comparison_results" in st.session_state:
        comp_data = st.session_state["scenario_comparison_results"]
        st.plotly_chart(plot_scenario_comparison(comp_data), use_container_width=True)

        summary_rows = []
        for s_name, data in comp_data.items():
            summary_rows.append({
                "Scenario": s_name,
                "Coverage (%)": data["coverage_pct"],
                "Total Required": data["total_demand"],
                "Total Staffed": data["covered_demand"],
                "Jain Fairness": data["jain_fairness_index"],
                "Workload Std Dev": data["std_total_shifts"],
                "Night Std Dev": data["std_night_shifts"],
                "CP-SAT Solve Time (s)": data["solver_time"],
                "Objective Score": data["objective_value"]
            })
        st.table(pd.DataFrame(summary_rows).set_index("Scenario"))
