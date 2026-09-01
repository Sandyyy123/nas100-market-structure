> **⚠️ Proprietary — All Rights Reserved.** © 2026 Sandeep Grover. This repository is licensed to Sandeep Grover and may **not** be used, run, copied, modified, distributed, or used to train models without prior written permission. Public visibility does not grant a license. See [LICENSE](LICENSE).

---

# NAS100 Market Structure Analysis

A lightweight, **research and decision-support** toolkit for the Nasdaq 100 (NAS100).
It analyses historical price data and reports market state, key levels, volatility,
pullback behaviour, drawdown, and risk-based position sizing.

> **It does not place trades.** No automated trading, no broker integration, no machine
> learning. Deterministic pandas/numpy logic only — every number is reproducible and auditable.

## What it computes

| Output | How |
|--------|-----|
| **Trend classification** (uptrend / downtrend / range / breakdown) | EMA-20 vs EMA-50 separation + Break-of-Structure escalation |
| **Support / resistance levels** | Fractal swing points clustered by proximity, ranked nearest-first with touch counts |
| **Break of Structure (BOS)** | Close beyond the most recent confirmed swing high/low |
| **ATR(14)** | True Range with Wilder smoothing, also as % of price |
| **Average pullback** | Mean / median retracement between consecutive swings, in % and ATR units |
| **Historical drawdown** | Max and current drawdown from running peak |
| **Position size** | Risk-based: `account x risk% / (stop distance x contract value)` |
| **Risk / reward** | R-multiple + breakeven win-rate for a planned entry/stop/target |

## Architecture

```
main.py                 CLI entry point + human / JSON report
nas100/
  data.py               CSV loader (+ reproducible synthetic series for demo)
  indicators.py         true_range, atr, swing_points, support_resistance, break_of_structure
  analysis.py           classify_trend, average_pullback, historical_drawdown
  risk.py               position_size, risk_reward
```

The layering is deliberate: `indicators` are pure primitives, `analysis` composes them into
market state, `risk` is independent arithmetic. Each module is unit-testable in isolation.

## Quickstart

```bash
pip install -r requirements.txt

# runs on a bundled synthetic NAS100-like series (no data needed):
python main.py --account 25000 --risk 1.0 --entry 16800 --stop 16550 --target 17300

# run on your own data (columns: date,open,high,low,close):
python main.py --csv nas100_daily.csv --account 25000 --risk 1.0

# machine-readable output:
python main.py --json
```

### Inputs
- **Historical OHLC** CSV (`date,open,high,low,close`) — or the built-in demo series.
- **Account size** (`--account`) and **risk per trade** (`--risk`, % of account).
- Optional planned **entry / stop / target** for sizing and R/R.
- **`--contract-value`**: $ per index point per unit (lot/CFD multiplier).

## Notes
- A "simple web page" front end (Streamlit/Flask) can wrap `build_report()` unchanged — the
  CLI and any UI share the exact same analysis core.
- Levels and BOS are sensitive to the swing `left/right` window; defaults (3/3) suit daily data.

---
*Decision-support only. Nothing here is financial advice or an execution system.*
