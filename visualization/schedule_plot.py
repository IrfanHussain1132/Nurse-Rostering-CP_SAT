"""Interactive schedule heatmap and table rendering."""
from typing import Optional, Dict
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from config import (
    OFF, MORNING, EVENING, NIGHT,
    SHIFT_NAMES, SHIFT_SHORT_NAMES, SHIFT_COLORS
)
from core.data_loader import RosteringProblem


def format_schedule_dataframe(
    problem: RosteringProblem,
    schedule: np.ndarray,
    changed_mask: Optional[np.ndarray] = None
) -> pd.DataFrame:
    """Converts numeric schedule matrix to labeled DataFrame for tabular display."""
    if schedule is None:
        return pd.DataFrame()

    day_cols = [f"Day {d}" for d in range(problem.num_days)]
    labels = {OFF: "Off", MORNING: "Morning", EVENING: "Evening", NIGHT: "Night"}

    df_data = []
    for i, nid in enumerate(problem.nurse_ids):
        row = {"Nurse": f"{nid} ({problem.nurses[i].name})"}
        row["Skill"] = "ICU" if problem.skilled[i] else "General"
        for d in range(problem.num_days):
            val = schedule[i, d]
            s_label = labels.get(val, "Off")
            if changed_mask is not None and changed_mask[i, d]:
                s_label += " 🔄"
            if not problem.avail[i, d]:
                s_label += " 🚫"
            row[day_cols[d]] = s_label
        df_data.append(row)

    return pd.DataFrame(df_data)


def create_schedule_heatmap(
    problem: RosteringProblem,
    schedule: np.ndarray,
    title: str = "Nurse Rostering Schedule Heatmap",
    changed_mask: Optional[np.ndarray] = None
) -> go.Figure:
    """Creates an interactive Plotly Heatmap showing nurse assignments."""
    if schedule is None:
        fig = go.Figure()
        fig.update_layout(title="No Schedule Available")
        return fig

    N, D = schedule.shape
    y_labels = [f"{problem.nurse_ids[i]} ({'ICU' if problem.skilled[i] else 'Gen'})" for i in range(N)]
    x_labels = [f"D{d} ({'Wknd' if problem.weekend[d] else 'Wkdy'})" for d in range(D)]

    # Map matrix values: -1 -> 0 (Off), 0 -> 1 (M), 1 -> 2 (E), 2 -> 3 (N)
    # This allows a categorical colorscale
    matrix_mapped = schedule + 1

    # Text matrix for cell annotations
    text_matrix = []
    for i in range(N):
        row_text = []
        for d in range(D):
            val = schedule[i, d]
            cell_txt = SHIFT_SHORT_NAMES.get(val, "Off")
            if not problem.avail[i, d]:
                cell_txt = "OFF (Leave)"
            if changed_mask is not None and changed_mask[i, d]:
                cell_txt += "*"
            row_text.append(cell_txt)
        text_matrix.append(row_text)

    # Discrete colorscale: Off(#E0E0E0), Morning(#F6C85F), Evening(#6F9FD8), Night(#5B4B8A)
    colorscale = [
        [0.0, "#E0E0E0"],
        [0.25, "#E0E0E0"],
        [0.25, "#F6C85F"],
        [0.5, "#F6C85F"],
        [0.5, "#6F9FD8"],
        [0.75, "#6F9FD8"],
        [0.75, "#5B4B8A"],
        [1.0, "#5B4B8A"]
    ]

    fig = go.Figure(data=go.Heatmap(
        z=matrix_mapped,
        x=x_labels,
        y=y_labels,
        text=text_matrix,
        texttemplate="%{text}",
        textfont={"size": 11, "color": "black"},
        colorscale=colorscale,
        showscale=False,
        xgap=2,
        ygap=2,
        hoverongaps=False,
        hovertemplate="Nurse: %{y}<br>Day: %{x}<br>Assignment: %{text}<extra></extra>"
    ))

    fig.update_layout(
        title={"text": title, "x": 0.5, "xanchor": "center"},
        xaxis_title="Planning Horizon (Days)",
        yaxis_title="Nurses",
        height=max(600, N * 28),
        margin=dict(l=80, r=40, t=50, b=50),
        yaxis=dict(autorange="reversed")
    )

    return fig
