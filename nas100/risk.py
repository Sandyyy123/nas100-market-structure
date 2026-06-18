"""Position sizing and risk/reward — pure arithmetic, no trade execution."""
from __future__ import annotations


def position_size(account_size: float, risk_pct: float, entry: float,
                  stop: float, contract_value: float = 1.0):
    """Risk-based position size.

    risk_amount = account_size * risk_pct/100
    units       = risk_amount / (|entry - stop| * contract_value)

    contract_value = $ per 1.0 index point per unit (e.g. CFD/lot multiplier).
    Returns sizing dict; NEVER places an order.
    """
    if entry == stop:
        raise ValueError("entry and stop cannot be equal (zero risk distance)")
    risk_amount = account_size * risk_pct / 100.0
    stop_distance = abs(entry - stop)
    risk_per_unit = stop_distance * contract_value
    units = risk_amount / risk_per_unit
    return {
        "risk_amount": round(risk_amount, 2),
        "stop_distance_points": round(stop_distance, 2),
        "risk_per_unit": round(risk_per_unit, 2),
        "suggested_units": round(units, 4),
        "notional_exposure": round(units * entry * contract_value, 2),
    }


def risk_reward(entry: float, stop: float, target: float):
    """R-multiple of a target relative to the stop distance."""
    risk = abs(entry - stop)
    reward = abs(target - entry)
    if risk == 0:
        raise ValueError("stop distance is zero")
    rr = reward / risk
    return {
        "risk_points": round(risk, 2),
        "reward_points": round(reward, 2),
        "rr_ratio": round(rr, 2),
        "breakeven_winrate_pct": round(100.0 / (1.0 + rr), 1),
    }
