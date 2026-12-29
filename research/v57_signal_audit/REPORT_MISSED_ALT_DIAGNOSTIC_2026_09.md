# V5.7 MISSED/ALT diagnostic comparison — Exness XAUUSD

Date: 2026-12-29. **Non-trading indicator event smoke**, not backtested trades.

## Evidence

- Frozen original baseline run: https://github.com/ayabenz/mt5/actions/runs/52439650883
- Diagnostic run: https://github.com/ayabenz/mt5/actions/runs/52440783421
- Both used independent SHA256-verified Exness custom MT5 snapshot restores; audited 24 monthly tick archives and the identical 2026-09-14 to 2026-09-18 M15 smoke window, requested Model=4.
- Diagnostic source `XAUUSD_MTF_V5_7_Diagnostic.mq5` is isolated from baseline. MetaEditor compile: **0 errors, 0 warnings**.

## Observed event counts

| Observed event | Frozen baseline | Diagnostic |
| --- | ---: | ---: |
| MAIN ACTIVATED | 22 | 22 |
| COUNTER ACTIVATED | 3 | 3 |
| EARLY WARNING | 53 | 53 |
| MAIN MISSED | 18 | 5 |
| MAIN LATE_AT_ACTIVATION | not distinguished | 13 |
| ALT ACTIVATED | 11 | 4 |
| MAIN SL | 12 | 12 |
| MAIN TP2 | 10 | 10 |
| COUNTER SL | 1 | 1 |
| COUNTER TP2 | 2 | 2 |
| ALT SL | 7 | 4 |
| ALT TP2 | 4 | 0 |
| Total event rows | 150 | 136 |

**Interpretation:** 13 of the 18 baseline MISSED cases are now classified as already too far away at activation (LATE_AT_ACTIVATION). ALT event count reduces from 11 to 4 while MAIN, COUNTER and EARLY activation counts stay invariant. The 4 ALT diagnostic setups have 4 SL status observations, which are *not filled trades*.

### Important remaining limitations

- Same-second timestamps have 1-second granularity; a tick-millisecond guard can still allow a post-activation MISSED within the same second. Thus two of five diagnostic MISSED events share the same timestamp second as their activation; this is not automatically the old defect. Event logger must include tick.time_msc and unique setup IDs for conclusive ordering.
- Setup SL/TP status is calculated without checking a filled order, broker minimum-lot restrictions, commission, slippage, margin or trade isolation; no actual PF, returns, or win rate.
- The diagnostic intentionally changes touch detection from M5 current-bar high/low (which can include pre-activation prices) to live bid/ask after activation, so this experiment is a *semantic sensitivity analysis*, not yet a validated repair of execution logic.
- Indicator OnCalculate still processes only newest M5 closed bar, does not reconstruct skipped bars, and state disappears after restart; it must be upgraded before historical validation.
- The Exness evidence window is only four-to-five trading days. It must not be generalized to longer data or holdout.

## Next prioritized experiment

1. Add deterministic `setup_id`, `origin_id` and `tick_time_msc` to both event logs.
2. Classify statuses precisely: `CREATED_IN_ZONE`, `CREATED_AWAY`, `TOUCHED_POST_ACTIVATION`, `MISSED_POST_ACTIVATION`, `SL_NO_FILL` and `TP_NO_FILL`.
3. Run independent event replay against tick bid/ask on a longer **training-only** non-holdout sample, with as-of timeframe snapshots and candle gap replay.
4. Only then add fill eligibility, 1% equity risk, fees/slippage, and risk-controlled backtest metrics. No profit optimization on untouched holdout.
