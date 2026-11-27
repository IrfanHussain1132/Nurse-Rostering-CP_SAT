"""Comparative plots for demand scenarios and repair strategies (Static vs Localized)."""
from typing import Dict, Any
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def plot_scenario_comparison(comparison_data: Dict[str, Dict[str, Any]]) -> go.Figure:
    """Creates a multi-metric bar chart comparing Low, Normal, and High demand scenarios."""
    scenarios = list(comparison_data.keys())
    coverage_vals = [comparison_data[s]["coverage_pct"] for s in scenarios]
    jain_vals = [comparison_data[s]["jain_fairness_index"] for s in scenarios]
    runtime_vals = [comparison_data[s]["solver_time"] for s in scenarios]
    total_shifts_vals = [comparison_data[s]["covered_demand"] for s in scenarios]

    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            "Coverage Percentage (%)",
            "Jain Fairness Index (0 to 1.0)",
            "CP-SAT Runtime (seconds)",
            "Total Shifts Staffed"
        )
    )

    # 1. Coverage
    fig.add_trace(
        go.Bar(x=scenarios, y=coverage_vals, marker_color="#27ae60", name="Coverage %"),
        row=1, col=1
    )
    # 2. Jain Fairness
    fig.add_trace(
        go.Bar(x=scenarios, y=jain_vals, marker_color="#2980b9", name="Jain Index"),
        row=1, col=2
    )
    # 3. Runtime
    fig.add_trace(
        go.Bar(x=scenarios, y=runtime_vals, marker_color="#8e44ad", name="Runtime (s)"),
        row=2, col=1
    )
    # 4. Total Staffed
    fig.add_trace(
        go.Bar(x=scenarios, y=total_shifts_vals, marker_color="#d35400", name="Total Shifts"),
        row=2, col=2
    )

    fig.update_layout(
        title_text="Demand Scenario Comparison (Low vs Normal vs High)",
        showlegend=False,
        template="plotly_white",
        height=550,
        margin=dict(l=50, r=40, t=80, b=50)
    )
    return fig


def plot_repair_comparison_summary(static_meta: Dict[str, Any], repair_meta: Dict[str, Any]) -> go.Figure:
    """Compares Static CP-SAT Re-plan vs Localized Repair."""
    methods = ["Static CP-SAT (Full Re-plan)", "Rolling-Horizon (Localized Repair)"]
    
    changed = [static_meta.get("changed_assignments", 0), repair_meta.get("changed_assignments", 0)]
    disruption = [static_meta.get("disruption_pct", 0.0), repair_meta.get("disruption_pct", 0.0)]
    time_taken = [static_meta.get("time", 0.0), repair_meta.get("time", 0.0)]

    fig = make_subplots(
        rows=1, cols=3,
        subplot_titles=("Changed Assignments (lower is better)", "Disruption % (lower is better)", "Runtime (s)")
    )

    fig.add_trace(
        go.Bar(x=methods, y=changed, marker_color=["#e74c3c", "#27ae60"], name="Changed"),
        row=1, col=1
    )
    fig.add_trace(
        go.Bar(x=methods, y=disruption, marker_color=["#e67e22", "#2ecc71"], name="Disruption %"),
        row=1, col=2
    )
    fig.add_trace(
        go.Bar(x=methods, y=time_taken, marker_color=["#34495e", "#3498db"], name="Time (s)"),
        row=1, col=3
    )

    fig.update_layout(
        title_text="Localized Repair vs Full Re-plan Baseline Comparison",
        showlegend=False,
        template="plotly_white",
        height=380,
        margin=dict(l=40, r=40, t=60, b=50)
    )
    return fig
