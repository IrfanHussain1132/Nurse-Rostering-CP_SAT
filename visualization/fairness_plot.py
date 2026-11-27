"""Fairness distribution plots: workload, night shifts, and weekend shifts."""
import numpy as np
import plotly.graph_objects as go
from core.data_loader import RosteringProblem
from core.metrics import calculate_workload_stats


def plot_workload_distribution(problem: RosteringProblem, schedule: np.ndarray) -> go.Figure:
    """Plots total shifts per nurse with average target benchmark."""
    total_shifts, _, _ = calculate_workload_stats(problem, schedule)
    mean_val = float(np.mean(total_shifts))
    std_val = float(np.std(total_shifts))

    nurse_labels = [f"{problem.nurse_ids[i]}" for i in range(problem.num_nurses)]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=nurse_labels,
        y=total_shifts,
        name="Total Shifts",
        marker_color="#2b5c8f",
        text=[f"{int(s)}" for s in total_shifts],
        textposition="auto"
    ))

    # Add mean line
    fig.add_hline(
        y=mean_val,
        line_dash="dash",
        line_color="#e74c3c",
        annotation_text=f"Mean: {mean_val:.1f} (Std: {std_val:.2f})",
        annotation_position="top right"
    )

    fig.update_layout(
        title={"text": f"Workload Distribution across Nurses (Std Dev: {std_val:.2f})", "x": 0.5},
        xaxis_title="Nurses",
        yaxis_title="Total Shifts Worked",
        template="plotly_white",
        height=400,
        margin=dict(l=40, r=40, t=50, b=40)
    )
    return fig


def plot_night_shift_distribution(problem: RosteringProblem, schedule: np.ndarray) -> go.Figure:
    """Plots night shifts per nurse to evaluate night-duty equity."""
    _, night_shifts, _ = calculate_workload_stats(problem, schedule)
    mean_val = float(np.mean(night_shifts))
    std_val = float(np.std(night_shifts))

    nurse_labels = [f"{problem.nurse_ids[i]}" for i in range(problem.num_nurses)]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=nurse_labels,
        y=night_shifts,
        name="Night Shifts",
        marker_color="#5B4B8A",
        text=[f"{int(s)}" for s in night_shifts],
        textposition="auto"
    ))

    fig.add_hline(
        y=mean_val,
        line_dash="dash",
        line_color="#e67e22",
        annotation_text=f"Mean: {mean_val:.1f} (Std: {std_val:.2f})",
        annotation_position="top right"
    )

    fig.update_layout(
        title={"text": f"Night Shift Distribution across Nurses (Std Dev: {std_val:.2f})", "x": 0.5},
        xaxis_title="Nurses",
        yaxis_title="Night Shifts Worked",
        template="plotly_white",
        height=380,
        margin=dict(l=40, r=40, t=50, b=40)
    )
    return fig


def plot_weekend_shift_distribution(problem: RosteringProblem, schedule: np.ndarray) -> go.Figure:
    """Plots weekend shifts per nurse to verify weekend assignment fairness."""
    _, _, weekend_shifts = calculate_workload_stats(problem, schedule)
    mean_val = float(np.mean(weekend_shifts))
    std_val = float(np.std(weekend_shifts))

    nurse_labels = [f"{problem.nurse_ids[i]}" for i in range(problem.num_nurses)]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=nurse_labels,
        y=weekend_shifts,
        name="Weekend Shifts",
        marker_color="#16a085",
        text=[f"{int(s)}" for s in weekend_shifts],
        textposition="auto"
    ))

    fig.add_hline(
        y=mean_val,
        line_dash="dash",
        line_color="#c0392b",
        annotation_text=f"Mean: {mean_val:.1f} (Std: {std_val:.2f})",
        annotation_position="top right"
    )

    fig.update_layout(
        title={"text": f"Weekend Shift Distribution across Nurses (Std Dev: {std_val:.2f})", "x": 0.5},
        xaxis_title="Nurses",
        yaxis_title="Weekend Shifts Worked",
        template="plotly_white",
        height=380,
        margin=dict(l=40, r=40, t=50, b=40)
    )
    return fig
