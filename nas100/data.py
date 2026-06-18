"""Data loading. Reads a historical OHLC CSV; falls back to a synthetic
NAS100-like series so the tool runs out-of-the-box for the demo."""
from __future__ import annotations

import numpy as np
import pandas as pd


REQUIRED = ["open", "high", "low", "close"]


def load_csv(path: str) -> pd.DataFrame:
    """Load OHLC data from CSV. Column names are lower-cased and validated.
    A 'date'/'datetime'/'time' column (if present) becomes the index."""
    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]
    for cand in ("date", "datetime", "time", "timestamp"):
        if cand in df.columns:
            df[cand] = pd.to_datetime(df[cand])
            df = df.set_index(cand)
            break
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"CSV missing required columns: {missing}")
    return df[REQUIRED + [c for c in df.columns if c not in REQUIRED]]


def synthetic(n: int = 500, seed: int = 7) -> pd.DataFrame:
    """Generate a reproducible synthetic NAS100-like daily OHLC series."""
    rng = np.random.default_rng(seed)
    # drift + regime shifts to exercise trend/range/breakdown logic
    rets = rng.normal(0.0009, 0.011, n)
    rets[int(n * 0.60):int(n * 0.70)] -= 0.006  # a sharp breakdown stretch
    price = 14000 * np.exp(np.cumsum(rets))
    close = price
    open_ = np.concatenate([[close[0]], close[:-1]])
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.004, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.004, n)))
    idx = pd.bdate_range("2023-01-02", periods=n)
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close}, index=idx)
