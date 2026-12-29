# V5.7 four-signal research (isolated)

Status: **MT5 original/instrumented/driver COMPILED (0 errors, 0 warnings); EXNESS SMOKE IN PROGRESS (not yet validated)**. Verified compile run: https://github.com/ayabenz/mt5/actions/runs/52439488099 .

Input audited: conversation attachment `XAUUSD_MTF_V5_7_Early_Entry.mq5` (version 5.70, indicator attached to M15). The original source is preserved at `research/v57_signal_audit/XAUUSD_MTF_V5_7_Early_Entry.mq5` with its exact trailing newline and SHA256 recorded in `source_manifest.json`. The separate instrumented version adds event logging without changing signal predicates. Compile parity passed; tester parity and Exness outcome are not yet established.

## Scope

Keep `ea-ci` automated agent and `main` untouched. Research MAIN, COUNTER, ALT, and EARLY independently before combining them. No parameter search on untouched holdout.

## Source-derived behavior

- MAIN: M5/M15/M30 same nonzero EMA20/EMA50 trend, M5 RSI above/below 50, M5 DI directional, M5 ADX >= 20 (default), M5 closed bullish/bearish reversal. Entry zone centered at M5 EMA20, halfwidth ATR14 * 0.25.
- COUNTER: M15 or M30 opposite-direction trend, closed M5 reversal near the most recent 40-bar extrema of M30/H1/H4/D1 (start shift 2; tolerance ATR14 * 0.5), M5 RSI changing toward trade direction, DI directional, ADX >= 15. Zone centered on EMA20, not the triggering S/R price.
- EARLY: M5/M15/M30 aligned, M5 ADX >= 15, optionally DI/RSI >/< 50. It emits only a warning arrow when direction changes from the stored value; EARLY episodes are NOT an independent entry stream.
- ALT: Originating MAIN/COUNTER setup marked missed after price travels 0.8 ATR beyond zone without detected touch, followed by closed M5 candle overlapping EMA20 +/- 0.2 ATR, directional close/reversal/DI, ADX >= 15 and relaxed RSI (>45 BUY or <55 SELL). Does not recheck MTF alignment.
- Setup outcome: BID for BUY, ASK for SELL; SL/TP2 are terminal by default, TP1 only if enabled; time expiry default disabled. This is an **advisory indicator**, with no execution.

## Pre-backtest correctness gates

1. Commit exact original indicator as **reference**, immutable SHA256 recorded. Do not change rules during parity tests.
2. Implement a tick-driven event-replay logger, with close-only M5 signal events, per-timeframe as-of snapshots, and explicit bar-open timestamps. Avoid processing only the latest M5 shift-1 if more than one bar elapsed.
3. Write append-only CSV events `signal_id,source_sha256,timestamp_utc,symbol,kind,direction,origin_id,zone_lo,zone_hi,sl,tp1,tp2,ema20_m5,atr14_m5,rsi14_m5,adx14_m5,plus_di,minus_di,t5,t15,t30,sr_tf,sr_price,bid,ask,spread,phase,reason`.
4. Track state independently for MAIN, COUNTER and ALT; do not count EARLY arrows as trades. Define EARLY->MAIN association window before analysis.
5. Replay both bid and ask ticks with exchange/broker timestamps, stable normalization, broker digits/tick size, no future candles, and conservative same-tick SL/TP collision handling.
6. Fix or explicitly flag observed issue: currently forming M5 bar may be mistaken for a retest of a zone that was created mid-bar; sequential intrabar tick events must define when a touch can begin.
7. Compare event output on two fresh runners from same restored Exness MT5 snapshot. Confirm restored history coverage, `CopyTicksRange` access, deterministic event count, SHA256 file hashes, and terminal log consistency.

## Dataset and splits

Preferred source: imported Exness XAUUSDm custom-symbol ticks, **only after actual snapshot/restoration and tick coverage have passed**. Do not silently substitute Dukascopy/HFM or generate missing ticks. Separate training 2023-01 to 2025-04, validation 2025-05 to 2026-01, untouched holdout 2026-02 to 2026-11 (do not optimize on it). If Exness begins only 2025-01, report training as **partial, not complete**, and withhold any full-2023 claim. December 2026 is a separate prospective evaluation month, not part of untouched holdout.

## Core output

For each type: event count, trading-session distribution, spread median/P90/P95/P99 at signal, MFE/MAE, SL/TP1/TP2 first passage, time to first passage, realized costs assumption, expected R. For EARLY: fraction that becomes MAIN with declared association horizon, lag/time-to-MAIN, and false warning rate. For ALT: conditional outcome among missed originals, with counterfactual no-entry. For COUNTER: breakdown by M30/H1/H4/D1 S/R (multiple overlaps must be preserved instead of last-wins label).

## Gates before reporting PF

- Static source parity and compiler log; tick coverage and parity against original observed signals; reproducible event CSV; holdout not used during development.
- Then model actual trade fills, spread, commission, slippage, no simultaneous symbol positions, and 1% max equity risk.
- Report **no realized PF, win rate, or profit** before authenticated tester artifacts exist.

## Execution evidence

- Compile: https://github.com/ayabenz/mt5/actions/runs/52439488099 (original, instrumented, driver: 0 errors and 0 warnings).
- Exness custom-tick smoke: https://github.com/ayabenz/mt5/actions/runs/52439650883 (check final status and artifacts; a trigger is not evidence of test completion).
- Workflow: `.github/workflows/v57-exness-smoke.yml` checks out pinned Exness infrastructure and runs a non-trading M15, Model=4 tester smoke.
- Recorder CSV is observational: it **does not** establish fill prices, historical completeness of all M5 signals, or profit factor.
