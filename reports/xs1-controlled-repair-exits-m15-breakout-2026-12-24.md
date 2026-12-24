# XAUUSD Strategy 1 — controlled repair attempt: exit management and replacement M15 breakout

Date: 2026-12-24. Branch: `ea-ci`, development only. Original EA `src/XAUUSD_HistData_Scalper_IDR18000.mq5` and `main` unmodified. No live/demo order execution.

## Problem investigated

Repeated negative Strategy 1 (M5 EMA20 pullback + RSI + M15/H1 EMA trend) results do not provide evidence of positive expectancy. Suspected causes:
1. Break-even and trailing stops might prematurely exit profitable trades.
2. Touch-of-EMA pullback does not show proven reversal and may enter temporary countertrend bounces.

No parameter optimization against validation (May 2025–Jan 2026) or untouched holdout (Feb–Nov 2026). Historical USD news is explicitly exempted in technical-only tester configurations; broker tick provenance, historical conversion and real fees/slippage not validated.

## Test A: isolate exit management, unchanged EA source

Workflow: https://github.com/ayabenz/mt5/actions/runs/51610088503 (8 independent MT5 jobs and comparator **SUCCESS**, identical ticks and bars in each period).

Four pinned setups: baseline BE+trailing; no trailing; no BE; fixed initial SL/TP only. In every variant original entry signal, volume calculation, **initial ATR Stop Loss**, **TP (RR=1:2)**, spread 0.50, risk 1%, daily DD 3%, total DD 10%, one position/symbol, and IDR18,000 risk bound remain. The `UseBE/UseTrailing=false` scenarios are **diagnostics**; they are not approved for live deployment.

| Period | Exit | Trades | Net P/L IDR | Profit Factor | Max equity DD |
|---|---|---:|---:|---:|---:|
| February 2025 | BE + trailing (baseline) | 27 | -103,626.30 | 0.84 | 6.26% |
| February 2025 | BE only | 26 | +94,731.86 | 1.15 | 5.44% |
| February 2025 | Trailing only | 25 | -131,974.32 | 0.79 | 6.03% |
| February 2025 | Fixed initial SL/TP | 24 | **+156,929.27** | **1.25** | 4.42% |
| Contiguous Q4 2024 | BE + trailing (baseline) | 70 | -595,447.33 | 0.57 | 9.96% |
| Contiguous Q4 2024 | BE only | 27 | -595,662.80 | 0.14 | 9.96% |
| Contiguous Q4 2024 | Trailing only | 106 | -595,258.11 | 0.76 | 9.96% |
| Contiguous Q4 2024 | Fixed initial SL/TP | 22 | -595,624.61 | 0.22 | 9.96% |

**Verdict:** A clear February in-sample improvement is *not* stable across Q4. All Q4 variants hit ~9.96% equity DD lock. Do not remove protective BE/trailing features in baseline; no exit variant is approved. Changes to trade count emerge from path dependence, capacity limitations and risk locks.

Files: `configs/histdata_exit_{baseline,no-trailing,no-be,fixed-exit}.set`, `diagnostics/run-xs1-exit-ablation.ps1`, `.github/workflows/xs1-exit-ablation-training.yml`.

## Test B: replace EMA20 pullback with closed-bar M15 structure breakout

New isolated research EA: `src/XAUUSD_HistData_Scalper_M15Breakout.mq5`.

Entry on completed M5 candle close crossing above highest high of **eight previous completed M15 candles** (BUY), or below lowest low (SELL). M15 reference bars start at shift 2 so the signal bar does not determine its own threshold. Completed M5 candle prior close must be on the opposite side, avoiding perpetual same-zone triggers. Original 3-way M5/M15/H1 EMA trend agreement and RSI bounds still required. **No current unfinished candle, post-entry value or ZigZag future pivot.** Standard initial SL 1.5×M5 ATR, RR 1:2, BE/trailing and all daily risk safeguards unchanged.

Workflow: https://github.com/ayabenz/mt5/actions/runs/51611156655 (four independent MetaEditor/MT5 jobs and comparator **SUCCESS**, source-tick/bar parity verified).

| Period | Entry | Trades | Net P/L IDR | Profit Factor | Max equity DD |
|---|---|---:|---:|---:|---:|
| February 2025 | EMA pullback baseline | 27 | -103,626.30 | 0.84 | 6.26% |
| February 2025 | M15 breakout | 15 | **+90,318.56** | **1.40** | 2.45% |
| Contiguous Q4 2024 | EMA pullback baseline | 70 | -595,447.33 | 0.57 | 9.96% |
| Contiguous Q4 2024 | M15 breakout | 27 | -570,461.34 | **0.16** | **10.08%** |

**Verdict: reject promotion.** 15 trades and PF 1.40 in February are insufficient, and a Q4 PF=0.16 with drawdown **exceeding 10%** fails the hard strategy research objectives. Risk locks cannot guarantee the precise 10% cap owing to tick/fill dynamics.

Files: `src/XAUUSD_HistData_Scalper_M15Breakout.mq5`, `diagnostics/run-xs1-m15-breakout.ps1`, `.github/workflows/xs1-m15-breakout-training.yml`.

## Reproducibility and next decision

Both CI comparisons required identical `XAUUSD_HISTDATA` ticks/bars per scenario and pinned February and Q4 original EA baseline metrics. All source and workflows are on `ea-ci` and were executed on Windows GitHub Actions; no fictitious compiler/backtest success.

**No verified profitable Strategy 1 improvement yet**, despite isolated positive February candidates. Further parameter combinations of ex-post winners would increase the risk of overfitting. The responsible next change is a *predeclared different entry design* and robust contiguous training evaluation with at least ~300 trades, better market/regime attribution and full-day return distribution, then frozen validation and untouched holdout. The requested +1% net/day remains an aspirational performance metric, not a guaranteed floor. Do not force a trade every day or increase risk beyond 1%.

## Engineering red flags

The current training account runs near equity DD=10% for Q4 on the same underlying historical series. Quoting +2R trades or isolated positive monthly P/L is not evidence of durable advantage. Calendar news exclusion and alternative external tick feed remain explicit limitations.

**No changes to actual default trading decisions have been promoted**. Production deployment remains blocked.
