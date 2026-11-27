"""Problem definition + loading of CSV data into numpy arrays."""
from dataclasses import dataclass, field
import numpy as np
import pandas as pd

from . import config as C
from .data_gen import DATA_DIR


@dataclass
class Problem:
    n_nurses: int
    n_days: int
    avail: np.ndarray        # (N, D) bool  - nurse available on day
    demand: np.ndarray       # (D, 3) int   - nurses required per shift
    skill_req: np.ndarray    # (D, 3) int   - min skilled nurses per shift
    skilled: np.ndarray      # (N,)  bool
    weekend: np.ndarray      # (D,)  bool
    start_day: int = 0       # days < start_day are history (frozen, not checked for coverage)
    nurse_ids: list = field(default_factory=list)
    dates: list = field(default_factory=list)

    def copy(self):
        return Problem(self.n_nurses, self.n_days, self.avail.copy(), self.demand.copy(),
                       self.skill_req.copy(), self.skilled.copy(), self.weekend.copy(),
                       self.start_day, list(self.nurse_ids), list(self.dates))


def load_nurses():
    return pd.read_csv(f"{DATA_DIR}/nurses.csv")


def load_leave():
    df = pd.read_csv(f"{DATA_DIR}/leave.csv", parse_dates=["start_date", "end_date"])
    return df


def build_problem(start_date, demand_df, horizon=C.HORIZON_DAYS):
    """demand_df: index = date, columns = [0,1,2] (nurses required per shift)."""
    nurses = load_nurses()
    leave = load_leave()
    dates = pd.date_range(start_date, periods=horizon, freq="D")
    N = len(nurses)
    avail = np.ones((N, horizon), dtype=bool)
    idx = {nid: i for i, nid in enumerate(nurses.nurse_id)}
    for _, r in leave.iterrows():
        for j, d in enumerate(dates):
            if r.start_date <= d <= r.end_date:
                avail[idx[r.nurse_id], j] = False
    demand = demand_df.loc[dates].to_numpy().astype(int)
    skill_req = np.tile(np.array([C.SKILLED_REQ[s] for s in range(C.N_SHIFTS)]), (horizon, 1))
    return Problem(N, horizon, avail, demand, skill_req, nurses.skilled.to_numpy().astype(bool),
                   np.asarray(dates.dayofweek >= 5), 0, list(nurses.nurse_id),
                   [d.date() for d in dates])
