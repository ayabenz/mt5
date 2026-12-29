# P3: May 2025 forensic validation and boundary-precision regression

Date: 2026-12-29. Branch `research/v57-signal-audit`. **May is now used for model debugging, not a clean untouched validation period.**

## Evidence
- Original independent May signal-parity run **failed closed**: https://github.com/ayabenz/mt5/actions/runs/52450669372
- 378 oracle events versus 379 independent replay activations/warnings; **one additional ALT SELL** at `2025-05-30T11:00:00.013Z` (tick `1748602800013`).
- Root cause: MAIN SELL source `XAUUSD_EXNESS-1748601900219-134` was `CREATED_BEYOND_THRESHOLD` in MT5 at `2025-05-30T10:45:00.219Z`, but the independent exported-price/ATR replay classified it `CREATED_AWAY`; then generated a spurious `MISSED_POST_ACTIVATION`, unlocking a false ALT SELL.
- The signal was at the boundary `zone_low - 0.8*ATR`, within **half a symbol tick** of the model's classification threshold. Original BID/ASK and indicator exports have limited quoted precision and are not suitable to infer the underlying boundary classification at sub-tick accuracy.

## Minimal conservative guard
- At setup creation, independent Replay now treats any sample within **0.5 tick** of the `0.8*ATR` moved-away boundary as `initially_far`. This is an explicit **conservative abstention**: it may suppress a genuine ALT near the threshold, but cannot introduce an extra ALT solely due to ambiguous quote precision.
- This does NOT modify the original P0 indicator, any EMA/RSI/ADX/ATR signal parameters or the live EA.
- Regressions reran on March: https://github.com/ayabenz/mt5/actions/runs/52451379735 — 386/386 signal identity, 0 missing, 0 extra, numerical level parity PASS. One half-tick ambiguity flagged; closed P&L of fee scenarios unchanged (-155.23 / -199.30 USD). Historical prices/fees remain modeled.
- Independent May rerun: https://github.com/ayabenz/mt5/actions/runs/52451379841 — **success**, 6,547,697 real Exness BID/ASK ticks, 5,987 closed M5 snapshots, 378 oracle signals, **378/378 replay matches**, 0 missing, 0 extra, price/bar/SL/TP level parity PASS, **one** conservative half-tick boundary ambiguity flagged.
- Synthetic buffered M5 callback-drop test re-run https://github.com/ayabenz/mt5/actions/runs/52451379775 passed after code change (5%, 10%, 25% delivery interruptions; exact lifecycle parity with retained history).

## Statistical integrity
May was used to find and correct this boundary case, hence **MAY IS NO LONGER AN UNTOUCHED VALIDATION MONTH**. It is a regression/diagnostic month. The untouched Feb–Nov 2026 holdout is still not queried or optimized.

Independent next check: June 2025 signal and numerical-level parity without any post-hoc tuning, `.github/workflows/v57-p3-june-validation.yml`. Do not interpret failure there as license to tune on the same slice; any further code changes must be followed by a fresh as-yet-untouched validation slice.

## Scope
All runs read-only, no broker orders, no historical May USD news export, no May profit metric; Exness native demo server OrderCheck remains unexecuted (only script compilation validated). The new guard does not imply production order execution parity.
