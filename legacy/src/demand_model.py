"""XGBoost demand prediction (nurses required per shift).

Design decisions worth explaining in the review:
* Features use ONLY information that is known LAG_DAYS (=14) days ahead
  (calendar features + lag-14 value + trailing 28-day mean shifted by 14 days),
  so the model can forecast the whole 14-day planning window without recursion/leakage.
* Time-based split (train on the past, test on the most recent 20%) - no shuffling.
* A naive baseline (same weekday last week) is evaluated so the ML gain is measurable.
* Demand uncertainty: a safety buffer = SAFETY_QUANTILE of positive validation residuals
  is added before rounding up  ->  required = round(pred + buffer).
"""
import json
import math
import os
import numpy as np
import pandas as pd
from xgboost import XGBRegressor

from . import config as C
from .data_gen import DATA_DIR

RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results")
FEATURES = ["shift", "dow", "is_weekend", "month", "doy_sin", "doy_cos", "lag14", "roll28"]


def load_history():
    df = pd.read_csv(f"{DATA_DIR}/demand_history.csv", parse_dates=["date"])
    df["shift"] = df["shift"].map({n: i for i, n in enumerate(C.SHIFT_NAMES)})
    return df.sort_values(["shift", "date"]).reset_index(drop=True)


def _calendar(df):
    d = df["date"]
    df["dow"] = d.dt.dayofweek
    df["is_weekend"] = (df["dow"] >= 5).astype(int)
    df["month"] = d.dt.month
    df["doy_sin"] = np.sin(2 * math.pi * d.dt.dayofyear / 365.25)
    df["doy_cos"] = np.cos(2 * math.pi * d.dt.dayofyear / 365.25)
    return df


def make_features(hist):
    """hist: long dataframe [date, shift, required] -> feature frame with lag features."""
    out = []
    for s, g in hist.groupby("shift"):
        g = g.sort_values("date").copy()
        g["lag14"] = g["required"].shift(C.LAG_DAYS)
        g["roll28"] = g["required"].rolling(28).mean().shift(C.LAG_DAYS)
        out.append(g)
    df = pd.concat(out)
    return _calendar(df).dropna().reset_index(drop=True)


def _model():
    return XGBRegressor(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.9,
                        colsample_bytree=0.9, random_state=0, n_jobs=2)


def train_and_evaluate(save=True):
    hist = load_history()
    df = make_features(hist)
    cut = df["date"].sort_values().iloc[int(len(df) * 0.8)]
    tr, te = df[df.date < cut], df[df.date >= cut]
    # validation slice from the training tail to estimate the safety buffer
    vcut = tr["date"].sort_values().iloc[int(len(tr) * 0.85)]
    tr_core, va = tr[tr.date < vcut], tr[tr.date >= vcut]

    m_val = _model().fit(tr_core[FEATURES], tr_core["required"])
    resid = va["required"].to_numpy() - m_val.predict(va[FEATURES])
    pos = resid[resid > 0]
    buffer = float(np.quantile(pos, C.SAFETY_QUANTILE)) if len(pos) else 0.0

    model = _model().fit(tr[FEATURES], tr["required"])       # final model on full train part
    pred = model.predict(te[FEATURES])
    y = te["required"].to_numpy()
    naive = te["lag14"].to_numpy()                            # naive: value 14 days ago
    rounded = np.round(pred + buffer)

    def mae(a, b): return float(np.mean(np.abs(a - b)))
    def rmse(a, b): return float(np.sqrt(np.mean((a - b) ** 2)))
    metrics = {
        "n_train_rows": int(len(tr)), "n_test_rows": int(len(te)),
        "xgboost_MAE": mae(y, pred), "xgboost_RMSE": rmse(y, pred),
        "naive_lag14_MAE": mae(y, naive), "naive_lag14_RMSE": rmse(y, naive),
        "safety_buffer": buffer,
        "coverage_without_buffer": float(np.mean(np.round(pred) >= y)),
        "coverage_with_buffer": float(np.mean(rounded >= y)),
        "avg_overstaff_with_buffer": float(np.mean(np.maximum(rounded - y, 0))),
    }
    if save:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        with open(f"{RESULTS_DIR}/demand_model_metrics.json", "w") as f:
            json.dump(metrics, f, indent=2)
        model.save_model(f"{RESULTS_DIR}/xgb_demand.json")
        with open(f"{RESULTS_DIR}/xgb_buffer.json", "w") as f:
            json.dump({"buffer": buffer}, f)
    return model, buffer, metrics


def load_model():
    path = f"{RESULTS_DIR}/xgb_demand.json"
    if not os.path.exists(path):
        return train_and_evaluate()[:2]
    m = XGBRegressor()
    m.load_model(path)
    with open(f"{RESULTS_DIR}/xgb_buffer.json") as f:
        return m, json.load(f)["buffer"]


def forecast(start_date, horizon=C.HORIZON_DAYS, model=None, buffer=None):
    """Return DataFrame (index=date, columns 0,1,2) with required nurses per shift for the window,
    forecast using only history known before start_date - LAG_DAYS (no leakage)."""
    if model is None:
        model, buffer = load_model()
    hist = load_history()
    start = pd.Timestamp(start_date)
    known = hist[hist.date < start]
    if known.empty:
        raise ValueError("no history before start_date")
    dates = pd.date_range(start, periods=horizon, freq="D")
    rows = []
    for s in range(C.N_SHIFTS):
        g = hist[hist["shift"] == s].set_index("date")["required"]
        for d in dates:
            lag_day = d - pd.Timedelta(days=C.LAG_DAYS)
            if lag_day not in g.index:       # lag day is in the future (beyond history)
                raise ValueError("start_date too far beyond history; retrain/extend history")
            r28 = g.loc[lag_day - pd.Timedelta(days=27): lag_day].mean()
            rows.append({"date": d, "shift": s, "lag14": g.loc[lag_day], "roll28": r28})
    f = _calendar(pd.DataFrame(rows))
    f["pred"] = model.predict(f[FEATURES])
    f["required"] = np.round(f["pred"] + buffer).astype(int)
    return f.pivot(index="date", columns="shift", values="required")


def actual_demand(start_date, horizon=C.HORIZON_DAYS):
    hist = load_history()
    dates = pd.date_range(start_date, periods=horizon, freq="D")
    p = hist[hist.date.isin(dates)].pivot(index="date", columns="shift", values="required")
    return p


if __name__ == "__main__":
    _, buf, m = train_and_evaluate()
    print(json.dumps(m, indent=2))
