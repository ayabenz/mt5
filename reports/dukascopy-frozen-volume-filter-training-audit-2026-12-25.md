# Dukascopy frozen causal-filter training audit — 2026-12-25

## Evidence and audit scope

- [GitHub Actions run 51765118832](https://github.com/ayabenz/mt5/actions/runs/51765118832): **success**, four existing simulator regression tests plus three filter anti-lookahead tests passed.
- [Trade-ledger artifact](https://github.com/ayabenz/mt5/actions/runs/51765118832): `dukascopy-training-four-arm-trade-audit`, with each arm's realized trades, entry UTC hour, side, exit reason, P/L and feature snapshot.
- Original source: verified Google Drive Dukascopy XAUUSD M1 BID/ASK OHLCV, training **2023-01-01 UTC inclusive through 2025-05-01 UTC exclusive**. No validation or untouched holdout loaded for selection.
- Simulation: EMA20/EMA50, RSI14, ATR14, completed M5 candle with M15/H1 closed confirmation; 1% risk budget; 3% daily / 10% max DD gates; SL=1.5 ATR, TP=1.5R. Bar-level stop-first approximations and no MT5 parity.
- Same illustrative costs for each arm: **USD 3.50 per lot per side** commission and **USD 0.05/oz** slippage, fixed USDIDR=18,000. Not verified broker terms.

## Results (same initial IDR 6,000,000)

| Frozen arm | Closed net IDR | PF | Closed trades | Estimated max DD |
|---|---:|---:|---:|---:|
| Baseline V2 | -616,769.14 | 0.6048 | 53 | 10.2795% |
| Relative volume >= 1.2x | -454,982.03 | 0.7301 | 62 | 10.6439% |
| Body strength >= 0.50 | -583,808.64 | 0.5361 | 41 | 10.6270% |
| Both filters | -570,057.86 | 0.3275 | 26 | 10.3433% |

The relative-volume filter's improved closed P/L **does not demonstrate positive expectancy** and its observed DD estimate is **worse** than baseline. Trade count can increase when filtering a path-dependent strategy because skipping a losing trade can leave capital/position capacity for a later entry; one must not interpret 62 vs 53 as a simple subset of executed baseline trades.

## Design and limitations

Relative-volume denominator is the arithmetic mean of **20 previously completed M5 bars** (shifted before rolling); the current completed M5 quote volume is only available at decision time. Candle body ratio uses completed M5 OHLC. Tests assert future volume changes cannot alter earlier features, incomplete candles are excluded, and filters cannot create an original signal.

Crucially, the existing V2 simulator does **not** independently establish a deployable strategy. Entry-minute excursions are omitted, historical USD news is explicitly not applied, margin/contract details and swap are assumptions, and tick/broker parity is not verified. The 10% DD stop can be overshot by a single bar adverse excursion and should not be advertised as a hard guarantee. A more complete broker-calibrated event-driven simulator plus historical news data is needed before further strategy selection.

**Decision:** no strategy promoted. No parameter optimization or model selection using May 2025–Jan 2026 validation or Feb–Nov 2026 holdout. Relative volume remains a research hypothesis, not a certified improvement. Keep baseline and audit logs for comparison.
