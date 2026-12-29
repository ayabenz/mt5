# P3 June 2025 Exness signal replay — precision-root-cause and regression

Date 2026-12-29. **June has become a diagnostic month; not an untouched model-validation month.**

## Observed failure and diagnosis
Original frozen as-of replay after May boundary guard: https://github.com/ayabenz/mt5/actions/runs/52452294454 — **FAILED CLOSED**, one missing MAIN SELL activation at `2025-06-20 07:45:00.334 UTC` (`1750405500334`). The underlying previous MAIN SELL setup (`XAUUSD_EXNESS-1750399800355-93`) closed at `2025-06-20 07:17:05.022 UTC` with `SL_NO_FILL` in MT5 indicator; independent replay retained it and therefore blocked the next MAIN.

Root cause: MQL5 tick capture wrote `DoubleToString(tick.ask,_Digits)`, rounding historical raw ASK to 2 decimals. The previous SL numeric level was `3355.49255996`; the oracle logged a rounded ASK `3355.49` even though the original unrounded quote exceeded the stop, so replay did not emit the preceding `SL_NO_FILL`. This is **data-precision loss in instrument export**, not a signal-filter defect.

## Minimal source fix
- Change `V57_P2_AsOfCapture.mq5` tick capture to write raw BID and ASK as `DoubleToString(quote,8)`; retain the closed-bar indicator source and strategy parameters unchanged.
- Add synthetic regression `test_june_stop_boundary_uses_unrounded_quote` demonstrating that ASK `3355.493` crosses SL `3355.49255996`, while export at two decimals `3355.49` fails to cross. No executable orders or real profit optimization.
- Re-run June MT5 Exness tester with the same date/model/runner and full original signal/level parity gates: https://github.com/ayabenz/mt5/actions/runs/52453097246 — **SUCCESS**, **372/372 signal events matched**, no missing/extra, numerical zone/SL/TP1/TP2 level parity PASS; 0 half-tick activation ambiguities, no natural M5 backfill on this sample.
- Independent May regression after precision change: https://github.com/ayabenz/mt5/actions/runs/52453097179 — **SUCCESS**, **378/378 matches**, no extra/missing, numerical level parity PASS, one conservative half-tick activation classification.

## Statistical guardrail
Both May and June 2025 slices were inspected to identify source-level precision problems. They are marked diagnostic/regression and **not** pristine validation for strategy quality. The first new frozen parity validation was scheduled on July 2025 with no model tweaks after creating `.github/workflows/v57-p3-july-validation.yml`.
This is a **signal/level replay validation only**: no May/June news archive, fee scenarios, native Exness OrderCheck, trading profit or fill-parity claim. February–November 2026 untouched holdout remains unused.
