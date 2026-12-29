# V5.7 P0 — deterministic event ordering audit, Exness real-tick smoke

Date: 2026-12-29

## Evidence

- Successful run: https://github.com/ayabenz/mt5/actions/runs/52442372083
- Artifact: `v57-exness-p0-52442372083` (event CSV, validator JSON, compiler logs and Exness coverage).
- Branch: `research/v57-signal-audit`.
- Frozen baseline and earlier diagnostic remain unchanged.
- Historical data: `XAUUSD_EXNESS` custom-symbol snapshot; 2025-2026 source reconciliation, 24 months, 171,103,655 ticks; no flagged months.
- Smoke: 2026-09-14 through 2026-09-18, M15, requested MT5 Model 4 (Every tick based on real ticks).
- Instrumented driver cannot open orders. Not a realized-trade backtest.

## Implemented

- `XAUUSD_MTF_V5_7_P0_EventReplay.mq5`: `event_seq`, `tick_time_msc`, stable setup ID `symbol-activation_msc-sequence`, ALT parent `origin_id`, broker bid/ask and zone/SL/TP fields.
- Creation classification: `CREATED_IN_ZONE`, `CREATED_AWAY`, `CREATED_BEYOND_THRESHOLD`.
- Subsequent `TOUCHED_POST_ACTIVATION` and `MISSED_POST_ACTIVATION` require strictly later tick_msc.
- Advisory terminal level events explicitly labeled `SL_NO_FILL` or `TP2_NO_FILL`.
- `validate_v57_p0_events.py` fails closed on schema, sequence discontinuities, timestamp reversal, missing/duplicate IDs, setup kind conflicts, missing ALT origin, incorrect direction and false post-activation chronology.

## Verified results

- Job conclusion: **success** (original restore, data readback, compile, tester, event validator and artifact upload).
- P0 event integrity status: `P0_EVENT_INTEGRITY_VALIDATED_NOT_TRADE_BACKTEST`.
- Total event rows: **156**; **29** unique setups; **0 validator failures**.
- MAIN: 22 ACTIVATED; 13 CREATED_BEYOND_THRESHOLD; 5 CREATED_AWAY; 4 CREATED_IN_ZONE; 5 MISSED_POST_ACTIVATION; 4 TOUCHED_POST_ACTIVATION; 12 SL_NO_FILL; 10 TP2_NO_FILL.
- COUNTER: 3 ACTIVATED; 2 CREATED_AWAY; 1 CREATED_IN_ZONE; 3 TOUCHED_POST_ACTIVATION; 1 SL_NO_FILL; 2 TP2_NO_FILL.
- ALT: 4 ACTIVATED; 4 CREATED_AWAY; 4 ORIGIN_LINK; 4 SL_NO_FILL.
- EARLY: 53 WARNING.
- Count of signal activation events is unchanged from previous diagnostic (MAIN 22, COUNTER 3, ALT 4, EARLY 53).

## What is *not* validated

- No complete gap backfill: `OnCalculate` still processes only the newest closed M5 bar. P0 is deterministic **logging** of observed events, not an engine that reconstructs missed M5 bars.
- Restart recovery and lifecycle persistence are absent; setup IDs are unique within a run, not cross-run absolute identifiers.
- No fill model: 29 setup activations are NOT 29 filled trades. SL_NO_FILL/TP2_NO_FILL represent level observations; profit factor, win rate, expectancy and returns remain unverified.
- Tick-model was requested as Model=4 and tester report existed; separate native-state audit does not directly prove tick data source inside each individual tester calculation.
- One short September 2026 window; no long training, validation or untouched holdout inference.
- `LATE_AT_ACTIVATION` from prior diagnostic is now `CREATED_BEYOND_THRESHOLD`, not an automatic MISSED entry. This is research classification, not strategy optimization.

## Recommended P1

Implement a truly ordered, historical M5 replay engine that backfills all elapsed closed bars, persists checkpointed setup state, and uses per-tick bid/ask fill eligibility; then evaluate fees, slippage and risk protection. Only after parity, training/validation, and a clean untouched holdout should any performance claim be considered.
