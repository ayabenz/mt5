# V5.7 P1 — Exness March 2025 dynamic OrderCalcProfit and margin validation

## Verifiable pipeline status
- Windows GitHub Actions run: https://github.com/ayabenz/mt5/actions/runs/52444364425 — **success**.
- Artifact: `v57-exness-p1-month-52444364425`.
- SHA256-verified Exness custom symbol restore, full 2025–2026 tick/readback audit, research driver MetaEditor compilation (0 errors/0 warnings), MT5 M15 requested Model=4 tester, offline fill estimator, M5 audit and artifact publication succeeded.
- Training-only window 2025-03-01 to 2025-03-31. **No 2026 untouched holdout was used**.
- 4,108,358 BID/ASK tick rows; 5,539 nonempty M5 bars; 5,539 broker `OrderCalcProfit` / `OrderCalcMargin` per-M5 time-series sample records.
- `simulate_p1_fills.py` used as-of M5-sampled profit conversion and margin rather than only its initial fixed coefficient. There is still no per-fill MT5 execution retcode or native real order.

## Results: provisional *simulated* zone fills
- 719 signal/state event records: 116 MAIN activations, 16 COUNTER, 9 ALT, 245 EARLY warnings.
- 25 estimated fills, 24 closed, 1 ALT BUY open at sample end.
- Estimated **realized-only** P&L: -358.97 USD; 10,000 USD starting notional; 9,641.03 USD closed-P&L equity, excluding open-position unrealized P&L.
- 7 winning and 17 losing simulated closes; maximum observed model mark-to-market drawdown 7.6661%.
- Entry requires a strictly post-activation market tick with executable ASK for BUY or BID for SELL inside the indicator's zone. The indicator's `TP2_NO_FILL` is **not** an executed trade.
- 87 setups already beyond the entry threshold at creation.
- 0 commission (unverified optimistic assumption); adverse 0.02 USD/oz entry and exit slippage assumption. Do not treat these as real broker costs.
- The net result is equal to previous static-coefficient pilot, but not proof that risk modelling has full broker parity. It only confirms this extra model did not change those aggregate metrics on March 2025.

## State recovery
- Independent MT5 two-session test: https://github.com/ayabenz/mt5/actions/runs/52444640269 — successful, resume_count 0 -> 1.
- State recovery is **opt-in** and only in separate `XAUUSD_MTF_V5_7_P1_Persistent.mq5`; the baseline and `ea-ci` EA remain unchanged.
- Crash-atomicity and interrupted writes not validated.

## Crucial incomplete requirements
- The M5 bar availability audit is not an as-of reconstruction of the V5.7 indicator MAIN/COUNTER/ALT/EARLY decision stream. P0 still processes latest closed M5 only. **Skipped-candle signal backfill remains unimplemented and unverified**.
- The fill estimator uses recorded P0 events and is not a true native MT5 order simulation. It does not enforce broker stops/fill retcodes; tick-size/stop-level constraints and stop-out execution are not parity-tested.
- No historical USD high-impact news blackout or trading-session restriction applied in this technical-only diagnostic run. This distinction must remain explicit until a verified historical news dataset and session definition are supplied.
- M5-sampled OrderCalcProfit/Margin are not equivalent to calculations at every order fill tick; conversion/contract specification can change.
- 2023–2024 Exness ticks are absent from available dataset; full January 2023–April 2025 training cannot be claimed. Do not optimize on Feb–Nov 2026 untouched holdout.
- No profitability claim, recommendation for deployment, or live trading authorization.

## Technical next step
Implement independent as-of multi-timeframe closed-M5 signal replay with deterministic state and gap recovery, verify parity against baseline event CSV with zero unexplained differences, then enforce realistic broker commission, news filter and native MQL5 order-risk parity on available non-holdout training/validation windows.
