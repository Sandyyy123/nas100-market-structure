"""Higher-level market-state analysis built on the raw indicators."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .indicators import atr, swing_points, support_resistance, break_of_structure


def classify_trend(df: pd.DataFrame, fast: int = 20, slow: int = 50,
                   range_band_pct: float = 0.75):
    """Classify the current market state as uptrend / downtrend / range / breakdown.

    Logic (deterministic, no ML):
      - fast & slow EMAs define direction; separation defines strength.
      - if EMAs are within range_band_pct of each other -> 'range'.
      - a recent bearish BOS while price < slow EMA escalates to 'breakdown'.
    """
    ema_fast = df["close"].ewm(span=fast, adjust=False).mean()
    ema_slow = df["close"].ewm(span=slow, adjust=False).mean()
    last_close = df["close"].iloc[-1]
    sep_pct = (ema_fast.iloc[-1] - ema_slow.iloc[-1]) / ema_slow.iloc[-1] * 100

    bos = break_of_structure(df)
    recent_bos = bos[-1]["type"] if bos else None

    if abs(sep_pct) < range_band_pct:
        state = "range"
    elif sep_pct > 0:
        state = "uptrend"
    else:
        state = "breakdown" if recent_bos == "bearish_BOS" and last_close < ema_slow.iloc[-1] else "downtrend"

    # trend strength 0-100 from EMA separation in ATR units
    a = atr(df).iloc[-1]
    strength = float(np.clip(abs(ema_fast.iloc[-1] - ema_slow.iloc[-1]) / a * 25, 0, 100)) if a else 0.0

    return {
        "state": state,
        "ema_fast": float(ema_fast.iloc[-1]),
        "ema_slow": float(ema_slow.iloc[-1]),
        "separation_pct": float(sep_pct),
        "trend_strength": round(strength, 1),
        "recent_bos": recent_bos,
    }


def average_pullback(df: pd.DataFrame, left: int = 3, right: int = 3):
    """Average retracement (in % and ATR units) between consecutive swings.

    For an uptrend leg high->next low we measure the drop; symmetric for downs.
    Returns mean/median pullback statistics.
    """
    sp = swing_points(df, left, right)
    pts = []
    for i in range(len(df)):
        if sp["swing_high"].iloc[i]:
            pts.append((i, df["high"].iloc[i], "H"))
        elif sp["swing_low"].iloc[i]:
            pts.append((i, df["low"].iloc[i], "L"))

    pullbacks_pct = []
    for (i1, p1, t1), (i2, p2, t2) in zip(pts, pts[1:]):
        if t1 != t2:
            pullbacks_pct.append(abs(p2 - p1) / p1 * 100)

    a = atr(df).iloc[-1]
    if not pullbacks_pct:
        return {"count": 0, "mean_pct": 0.0, "median_pct": 0.0, "mean_atr": 0.0}
    arr = np.array(pullbacks_pct)
    mean_price_move = arr.mean() / 100 * df["close"].iloc[-1]
    return {
        "count": len(arr),
        "mean_pct": round(float(arr.mean()), 2),
        "median_pct": round(float(np.median(arr)), 2),
        "mean_atr": round(float(mean_price_move / a), 2) if a else 0.0,
    }


def historical_drawdown(df: pd.DataFrame):
    """Max drawdown and current drawdown from running peak of close."""
    close = df["close"]
    running_max = close.cummax()
    dd = (close - running_max) / running_max * 100
    return {
        "max_drawdown_pct": round(float(dd.min()), 2),
        "current_drawdown_pct": round(float(dd.iloc[-1]), 2),
        "peak_close": round(float(running_max.iloc[-1]), 2),
    }
