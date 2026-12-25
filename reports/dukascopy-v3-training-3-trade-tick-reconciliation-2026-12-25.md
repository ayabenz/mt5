# V3 training trade-level tick reconciliation — 2026-12-25

## Verified execution

- **Workflow:** https://github.com/ayabenz/mt5/actions/runs/51770598317 — `success`.
- **Artifact:** `dukascopy-v3-real-signal-three-day-tick-reconciliation` (ID 17842851263), includes sampled dates and per-trade tick versus V3 report.
- Regression tests: **9/9 passed** (5 tick/M1 audit tests + 4 trade replay tests).
- M1 training shards 2023–2025 downloaded from existing Drive, hashes verified against manifests. No re-download of years of history.
- Tick data downloaded for **three selected days only:** 2023-01-05, 2023-01-06, 2023-01-09 UTC.
- Selection was deterministic: earliest three distinct training UTC dates with a same-day closed V3 baseline simulated position. It did not use trade P/L to choose dates. No validation or untouched holdout data was used.

## Market-data alignment

| Training date UTC | M1 matched / source | OHLC discrepancy across 8 Bid/Ask prices | Median tick spread USD/oz | p95 spread USD/oz | Max tick spread USD/oz |
|---|---:|---:|---:|---:|---:|
| 2023-01-05 | 1380/1380 | 0 | 0.334 | 0.400 | 1.596 |
| 2023-01-06 | 1320/1320 | 0 | 0.337 | 0.417 | 3.052 |
| 2023-01-09 | 1380/1380 | 0 | 0.330 | 0.388 | 1.366 |

All 4,080 matched M1 candles were reconstructed with **zero deviation** in Bid/Ask open, high, low, close. These are point-in-time checks for only three selected trading days, not a proof of the entire 2021–2026 corpus.

## Chronological tick-level checks of V3 baseline simulated positions

| Entry UTC | Exit direction per V3 | First tick touch UTC | V3 P/L (IDR) | Tick first-quote-touch proxy P/L (IDR) | Difference (tick minus V3, IDR) |
|---|---|---|---:|---:|---:|
| 2023-01-05 16:40 | SL | 2023-01-05 17:22:13.513 | -59,730.44 | -60,246.00 | -515.56 |
| 2023-01-06 10:20 | SL | 2023-01-06 10:41:33.112 | -35,885.68 | -36,126.00 | -240.32 |
| 2023-01-09 13:15 | TP | 2023-01-09 13:50:12.658 | +49,022.48 | +49,320.00 | +297.52 |

Summary:
- **3/3** entry first-tick quotes matched V3 M1-open assumed entries.
- **3/3** first-touched SL/TP reasons matched V3.
- **3/3** first-touch UTC minutes matched the V3 exit-minute timestamps.
- **0/3** tick price paths required an alternative SL-first assumption for the sampled executed trades.
- No censored cases or missing selected-date tick candle coverage.

## Critical limitations and decision

- These are *simulated strategy* trades, **NOT executed broker transactions**.
- Tick replay uses first Dukascopy quote crossing the unchanged V3 stop/take barriers, not guaranteed trade fills, exchange priority, execution latency, swap, stop-level constraints, or historical USD news gating.
- The proxy P/L calculation uses prior fixed research assumptions: 100 oz/lot, USDIDR 18,000, commission USD 3.50/lot/side, slippage USD 0.05/oz. They are not verified broker terms.
- Three chronological training trades form a tiny sample. They do not certify stop-first accuracy for all V3 positions or demonstrate an edge; no strategy is promoted.
- Baseline V3 full training result is unchanged: **−IDR 620,025.06, PF 0.6036, max equity DD estimate 10.33%**, over 53 closed simulated trades. Relative volume filter PF 0.7301 and equity DD 10.54%, also not deployable.
- The V3 model still lacks historical high-impact USD news filter, verified `OrderCalcProfit` sizing, full broker commission/slippage/margin/swap, BE/trailing, and MT5 tick execution parity.

**Next action:** increase *pre-registered* coverage to a representative broader training-only trade sample (including different years, spread regimes and same-entry-minute SL/TP ambiguities), then calibrate verified broker parameters. Continue to reserve 2025-05–2026-01 validation and 2026-02–2026-11 untouched holdout for later independent evaluation. Do not loosen drawdown limits to force profits.
