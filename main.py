#!/usr/bin/env python3
"""NAS100 Market Structure Analysis - command-line entry point.

Examples
--------
    # run on the bundled synthetic series (no data needed):
    python main.py --account 25000 --risk 1.0

    # run on your own historical CSV (columns: date,open,high,low,close):
    python main.py --csv nas100_daily.csv --account 25000 --risk 1.0 \
        --entry 15250 --stop 15100 --target 15550

This is a RESEARCH and DECISION-SUPPORT tool. It does not place trades.
"""
from __future__ import annotations

import argparse
import json

from nas100.data import load_csv, synthetic
from nas100.analysis import (classify_trend, average_pullback, historical_drawdown)
from nas100.indicators import atr, support_resistance, break_of_structure
from nas100.risk import position_size, risk_reward


def build_report(df, args) -> dict:
    last_close = float(df["close"].iloc[-1])
    trend = classify_trend(df)
    sup, res = support_resistance(df)
    pull = average_pullback(df)
    dd = historical_drawdown(df)
    a = float(atr(df).iloc[-1])
    bos = break_of_structure(df)

    report = {
        "as_of": str(df.index[-1]),
        "last_close": round(last_close, 2),
        "atr_14": round(a, 2),
        "atr_pct_of_price": round(a / last_close * 100, 2),
        "trend": trend,
        "support_levels": [{"price": round(s["price"], 2), "touches": s["touches"]} for s in sup],
        "resistance_levels": [{"price": round(r["price"], 2), "touches": r["touches"]} for r in res],
        "average_pullback": pull,
        "drawdown": dd,
        "break_of_structure_events": len(bos),
        "last_bos": ({"type": bos[-1]["type"], "level": bos[-1]["level"]} if bos else None),
    }

    if args.entry and args.stop:
        report["position_sizing"] = position_size(
            args.account, args.risk, args.entry, args.stop, args.contract_value)
        if args.target:
            report["risk_reward"] = risk_reward(args.entry, args.stop, args.target)
    return report


def print_human(rep: dict) -> None:
    t = rep["trend"]
    print("=" * 58)
    print(f"  NAS100 MARKET STRUCTURE REPORT  ({rep['as_of']})")
    print("=" * 58)
    print(f"  Last close        : {rep['last_close']}")
    print(f"  ATR(14)           : {rep['atr_14']}  ({rep['atr_pct_of_price']}% of price)")
    print(f"  Market state      : {t['state'].upper()}  (strength {t['trend_strength']}/100)")
    print(f"  EMA20 / EMA50     : {t['ema_fast']:.1f} / {t['ema_slow']:.1f}  (sep {t['separation_pct']:.2f}%)")
    print(f"  Last BOS          : {rep['last_bos']}")
    print("-" * 58)
    print("  Resistance (nearest first):")
    for r in rep["resistance_levels"]:
        print(f"      {r['price']:>10}   ({r['touches']} touch)")
    print("  Support (nearest first):")
    for s in rep["support_levels"]:
        print(f"      {s['price']:>10}   ({s['touches']} touch)")
    print("-" * 58)
    p = rep["average_pullback"]
    print(f"  Avg pullback      : {p['mean_pct']}%  (median {p['median_pct']}%, ~{p['mean_atr']} ATR, n={p['count']})")
    d = rep["drawdown"]
    print(f"  Max drawdown      : {d['max_drawdown_pct']}%   current {d['current_drawdown_pct']}%")
    if "position_sizing" in rep:
        ps = rep["position_sizing"]
        print("-" * 58)
        print(f"  Risk amount       : ${ps['risk_amount']}  (stop {ps['stop_distance_points']} pts)")
        print(f"  Suggested units   : {ps['suggested_units']}  (notional ${ps['notional_exposure']})")
    if "risk_reward" in rep:
        rr = rep["risk_reward"]
        print(f"  Risk / reward     : {rr['rr_ratio']}R   breakeven win-rate {rr['breakeven_winrate_pct']}%")
    print("=" * 58)


def main() -> None:
    ap = argparse.ArgumentParser(description="NAS100 market-structure research tool (no trading).")
    ap.add_argument("--csv", help="historical OHLC CSV (date,open,high,low,close)")
    ap.add_argument("--account", type=float, default=25000, help="account size")
    ap.add_argument("--risk", type=float, default=1.0, help="risk per trade in %% of account")
    ap.add_argument("--entry", type=float, help="planned entry price")
    ap.add_argument("--stop", type=float, help="planned stop price")
    ap.add_argument("--target", type=float, help="planned target price")
    ap.add_argument("--contract-value", type=float, default=1.0, dest="contract_value",
                    help="$ per index point per unit (lot/CFD multiplier)")
    ap.add_argument("--json", action="store_true", help="emit JSON instead of a human report")
    args = ap.parse_args()

    df = load_csv(args.csv) if args.csv else synthetic()
    rep = build_report(df, args)
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        print_human(rep)


if __name__ == "__main__":
    main()
