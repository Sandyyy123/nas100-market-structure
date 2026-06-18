"""Core market-structure indicators for NAS100 analysis.

Pure-Python / pandas implementations. No machine learning, no broker calls.
Every function takes an OHLC DataFrame with columns: open, high, low, close.
"""
from __future__ import annotations

import pandas as pd


def true_range(df: pd.DataFrame) -> pd.Series:
    """True Range = max(H-L, |H-prevC|, |L-prevC|)."""
    prev_close = df["close"].shift(1)
    h_l = df["high"] - df["low"]
    h_pc = (df["high"] - prev_close).abs()
    l_pc = (df["low"] - prev_close).abs()
    return pd.concat([h_l, h_pc, l_pc], axis=1).max(axis=1)


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Average True Range using Wilder's smoothing (RMA)."""
    tr = true_range(df)
    return tr.ewm(alpha=1.0 / period, adjust=False).mean()


def swing_points(df: pd.DataFrame, left: int = 3, right: int = 3) -> pd.DataFrame:
    """Fractal swing highs / lows.

    A bar is a swing high if its high is the max over the window
    [i-left, i+right]; symmetric for swing lows.
    Returns a DataFrame with boolean columns swing_high / swing_low.
    """
    highs = df["high"].values
    lows = df["low"].values
    n = len(df)
    sh = [False] * n
    sl = [False] * n
    for i in range(left, n - right):
        window_h = highs[i - left : i + right + 1]
        window_l = lows[i - left : i + right + 1]
        if highs[i] == window_h.max() and (window_h == highs[i]).sum() == 1:
            sh[i] = True
        if lows[i] == window_l.min() and (window_l == lows[i]).sum() == 1:
            sl[i] = True
    return pd.DataFrame({"swing_high": sh, "swing_low": sl}, index=df.index)


def support_resistance(df: pd.DataFrame, left: int = 3, right: int = 3,
                       n_levels: int = 5, tol_pct: float = 0.25):
    """Cluster recent swing points into support / resistance levels.

    Levels within tol_pct of each other are merged (volume of touches kept).
    Returns (supports, resistances) as lists of dicts {price, touches}.
    """
    sp = swing_points(df, left, right)
    last_price = df["close"].iloc[-1]

    raw_res = df.loc[sp["swing_high"], "high"].tolist()
    raw_sup = df.loc[sp["swing_low"], "low"].tolist()

    def cluster(prices):
        prices = sorted(prices)
        clusters = []
        for p in prices:
            if clusters and abs(p - clusters[-1]["price"]) / clusters[-1]["price"] * 100 <= tol_pct:
                c = clusters[-1]
                c["touches"] += 1
                c["price"] = (c["price"] * (c["touches"] - 1) + p) / c["touches"]
            else:
                clusters.append({"price": p, "touches": 1})
        return clusters

    res = [c for c in cluster(raw_res) if c["price"] > last_price]
    sup = [c for c in cluster(raw_sup) if c["price"] < last_price]

    # nearest-first, strongest by touches as tiebreak
    res.sort(key=lambda c: (c["price"] - last_price))
    sup.sort(key=lambda c: (last_price - c["price"]))
    return sup[:n_levels], res[:n_levels]


def break_of_structure(df: pd.DataFrame, left: int = 3, right: int = 3):
    """Detect Break of Structure (BOS) events.

    Bullish BOS  = close above the most recent confirmed swing high.
    Bearish BOS  = close below the most recent confirmed swing low.
    Returns a list of dicts {index, type, level, price}.
    """
    sp = swing_points(df, left, right)
    events = []
    last_high = None
    last_low = None
    for i in range(len(df)):
        if sp["swing_high"].iloc[i]:
            last_high = df["high"].iloc[i]
        if sp["swing_low"].iloc[i]:
            last_low = df["low"].iloc[i]
        c = df["close"].iloc[i]
        if last_high is not None and c > last_high:
            events.append({"index": df.index[i], "type": "bullish_BOS",
                           "level": float(last_high), "price": float(c)})
            last_high = None  # consumed until next swing forms
        elif last_low is not None and c < last_low:
            events.append({"index": df.index[i], "type": "bearish_BOS",
                           "level": float(last_low), "price": float(c)})
            last_low = None
    return events
