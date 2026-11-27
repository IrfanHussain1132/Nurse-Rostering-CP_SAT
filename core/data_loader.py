"""Data loading and data structures for Nurse Rostering problem instances."""
import os
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import numpy as np
import pandas as pd

from config import (
    OFF, MORNING, EVENING, NIGHT, N_SHIFTS,
    DEFAULT_HORIZON_DAYS, DEFAULT_MAX_CONSECUTIVE_DAYS, DEFAULT_MAX_WEEKLY_SHIFTS
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")


@dataclass
class Nurse:
    nurse_id: str
    name: str
    skills: List[str]
    is_skilled: bool
    max_weekly_shifts: int = DEFAULT_MAX_WEEKLY_SHIFTS
    max_consecutive_days: int = DEFAULT_MAX_CONSECUTIVE_DAYS
    available_days: List[bool] = field(default_factory=list)
    preferences: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.nurse_id,
            "name": self.name,
            "skills": self.skills,
            "is_skilled": self.is_skilled,
            "max_weekly_shifts": self.max_weekly_shifts,
            "max_consecutive_days": self.max_consecutive_days,
            "available_days": self.available_days,
            "preferences": self.preferences
        }


@dataclass
class RosteringProblem:
    num_nurses: int
    num_days: int
    nurses: List[Nurse]
    avail: np.ndarray             # (N, D) bool
    demand: np.ndarray            # (D, S) int
    skill_req: np.ndarray         # (D, S) int
    skilled: np.ndarray           # (N,) bool
    weekend: np.ndarray           # (D,) bool
    scenario_name: str = "Normal"
    start_day: int = 0            # Days < start_day are frozen history
    nurse_ids: List[str] = field(default_factory=list)
    nurse_names: List[str] = field(default_factory=list)
    preferences: List[Dict[str, Any]] = field(default_factory=list)
    max_weekly_shifts: np.ndarray = field(default_factory=lambda: np.array([]))
    max_consecutive_days: np.ndarray = field(default_factory=lambda: np.array([]))

    def copy(self) -> "RosteringProblem":
        return RosteringProblem(
            num_nurses=self.num_nurses,
            num_days=self.num_days,
            nurses=[n for n in self.nurses],
            avail=self.avail.copy(),
            demand=self.demand.copy(),
            skill_req=self.skill_req.copy(),
            skilled=self.skilled.copy(),
            weekend=self.weekend.copy(),
            scenario_name=self.scenario_name,
            start_day=self.start_day,
            nurse_ids=list(self.nurse_ids),
            nurse_names=list(self.nurse_names),
            preferences=[p.copy() for p in self.preferences],
            max_weekly_shifts=self.max_weekly_shifts.copy(),
            max_consecutive_days=self.max_consecutive_days.copy()
        )


def load_nurses(data_dir: str = DATA_DIR) -> pd.DataFrame:
    path = os.path.join(data_dir, "nurses.csv")
    if os.path.exists(path):
        return pd.read_csv(path)
    # Default fallback
    data = []
    for i in range(1, 25):
        nid = f"N{i:02d}"
        skilled = 1 if i in [2, 9, 10, 13, 14, 17, 19, 23] else 0
        skills = "general,icu" if skilled else "general"
        data.append({
            "nurse_id": nid,
            "name": f"Nurse {nid}",
            "skills": skills,
            "max_weekly_shifts": DEFAULT_MAX_WEEKLY_SHIFTS,
            "max_consecutive_days": DEFAULT_MAX_CONSECUTIVE_DAYS
        })
    return pd.DataFrame(data)


def load_demand_table(data_dir: str = DATA_DIR) -> pd.DataFrame:
    path = os.path.join(data_dir, "demand.csv")
    if os.path.exists(path):
        return pd.read_csv(path)
    raise FileNotFoundError(f"Demand data not found at {path}")


def load_leave_table(data_dir: str = DATA_DIR) -> pd.DataFrame:
    path = os.path.join(data_dir, "leave.csv")
    if os.path.exists(path):
        return pd.read_csv(path)
    return pd.DataFrame(columns=["nurse_id", "start_day", "end_day", "reason"])


def load_preferences_table(data_dir: str = DATA_DIR) -> pd.DataFrame:
    path = os.path.join(data_dir, "preferences.csv")
    if os.path.exists(path):
        return pd.read_csv(path)
    return pd.DataFrame(columns=["nurse_id", "day", "shift", "preference_type", "weight"])


def load_problem(
    data_dir: str = DATA_DIR,
    scenario: str = "Normal",
    num_days: int = DEFAULT_HORIZON_DAYS,
    start_day: int = 0
) -> RosteringProblem:
    """Build and return a RosteringProblem instance based on CSV data."""
    nurses_df = load_nurses(data_dir)
    demand_df = load_demand_table(data_dir)
    leave_df = load_leave_table(data_dir)
    pref_df = load_preferences_table(data_dir)

    num_nurses = len(nurses_df)
    nurse_ids = list(nurses_df["nurse_id"])
    nurse_names = list(nurses_df["name"]) if "name" in nurses_df else [f"Nurse {nid}" for nid in nurse_ids]
    
    # Parse skills
    skilled_arr = np.zeros(num_nurses, dtype=bool)
    nurses_list: List[Nurse] = []
    
    for idx, row in nurses_df.iterrows():
        nid = row["nurse_id"]
        skills_str = str(row["skills"]) if "skills" in row else ""
        skills = [s.strip().lower() for s in skills_str.split(",") if s.strip()]
        is_icu = "icu" in skills or (row.get("skilled", 0) == 1)
        skilled_arr[idx] = is_icu
        
        max_weekly = int(row.get("max_weekly_shifts", DEFAULT_MAX_WEEKLY_SHIFTS))
        max_consec = int(row.get("max_consecutive_days", DEFAULT_MAX_CONSECUTIVE_DAYS))
        
        nurse_obj = Nurse(
            nurse_id=nid,
            name=row.get("name", f"Nurse {nid}"),
            skills=skills,
            is_skilled=is_icu,
            max_weekly_shifts=max_weekly,
            max_consecutive_days=max_consec,
            available_days=[True] * num_days,
            preferences=[]
        )
        nurses_list.append(nurse_obj)

    # Nurse id to index
    id_to_idx = {nid: i for i, nid in enumerate(nurse_ids)}

    # Initialize availability matrix (N, D)
    avail = np.ones((num_nurses, num_days), dtype=bool)
    for _, row in leave_df.iterrows():
        nid = str(row["nurse_id"])
        if nid in id_to_idx:
            n_idx = id_to_idx[nid]
            s_day = int(row["start_day"])
            e_day = int(row["end_day"])
            for d in range(max(0, s_day), min(num_days, e_day + 1)):
                avail[n_idx, d] = False

    # Update nurse available_days
    for i, nurse in enumerate(nurses_list):
        nurse.available_days = list(avail[i])

    # Parse demand for the selected scenario
    demand_matrix = np.zeros((num_days, N_SHIFTS), dtype=int)
    skill_req_matrix = np.zeros((num_days, N_SHIFTS), dtype=int)

    scen_rows = demand_df[demand_df["scenario"].str.lower() == scenario.lower()]
    if scen_rows.empty:
        # Fallback to Normal if scenario not found
        scen_rows = demand_df[demand_df["scenario"].str.lower() == "normal"]

    shift_name_to_code = {"morning": MORNING, "evening": EVENING, "night": NIGHT}

    for _, row in scen_rows.iterrows():
        d = int(row["day"])
        if 0 <= d < num_days:
            s_name = str(row["shift"]).lower()
            if s_name in shift_name_to_code:
                s_code = shift_name_to_code[s_name]
                demand_matrix[d, s_code] = int(row["required_staff"])
                skill_req_matrix[d, s_code] = int(row["skilled_required"])

    # Weekend array: days 5, 6, 12, 13 (Saturday, Sunday on standard 7-day cycle)
    weekend = np.array([(d % 7 == 5 or d % 7 == 6) for d in range(num_days)], dtype=bool)

    # Preferences list
    preferences_list = []
    for _, row in pref_df.iterrows():
        nid = str(row["nurse_id"])
        d = int(row["day"])
        if 0 <= d < num_days and nid in id_to_idx:
            s_str = str(row["shift"]).lower()
            s_code = shift_name_to_code.get(s_str, -1) if s_str != "all" else -1
            pref_dict = {
                "nurse_id": nid,
                "nurse_idx": id_to_idx[nid],
                "day": d,
                "shift": s_code,
                "type": str(row["preference_type"]).lower(),
                "weight": int(row.get("weight", 2))
            }
            preferences_list.append(pref_dict)
            nurses_list[id_to_idx[nid]].preferences.append(pref_dict)

    max_weekly_arr = np.array([n.max_weekly_shifts for n in nurses_list], dtype=int)
    max_consec_arr = np.array([n.max_consecutive_days for n in nurses_list], dtype=int)

    return RosteringProblem(
        num_nurses=num_nurses,
        num_days=num_days,
        nurses=nurses_list,
        avail=avail,
        demand=demand_matrix,
        skill_req=skill_req_matrix,
        skilled=skilled_arr,
        weekend=weekend,
        scenario_name=scenario,
        start_day=start_day,
        nurse_ids=nurse_ids,
        nurse_names=nurse_names,
        preferences=preferences_list,
        max_weekly_shifts=max_weekly_arr,
        max_consecutive_days=max_consec_arr
    )
