# V5.7 P1 training-week evidence — Exness 10–14 March 2025

Status: **MT5 tick capture + P0 event recorder + offline fill estimator executed successfully**. This is a research execution-estimate, not a native MT5 order execution parity report.

## Run and provenance
- Verified GitHub Actions run: https://github.com/ayabenz/mt5/actions/runs/52443466672
- Artifact: `v57-exness-p1-52443466672` (`events.csv`, source compiler logs, simulator checkpoint and fill-estimate JSON).
- Exness custom symbol: `XAUUSD_EXNESS`. SHA256 native restore and 24-month source reconciliation completed successfully.
- Tester requested M15, Model=4 (Every tick based on real ticks), 2025-03-10 through 2025-03-14; no real or demo orders.
- Training-only partial Exness coverage: Exness snapshot does not contain 2023–2024.
- MQL5 recorder generates real bid/ask quotes with time_msc; Python simulator processed 861,570 quotes.

## Observations
- 118 P0 event rows.
- 20 MAIN ACTIVATED, 1 COUNTER ACTIVATED, 53 EARLY WARNING; no ALT activated in this window.
- 18 creation events were CREATED_BEYOND_THRESHOLD (17 MAIN and 1 COUNTER).
- **0 simulated fills; 0 closed trades; realized estimated P&L 0.0**, because the eligibility condition (new post-activation tick with direction-specific executable quote inside the prescribed EMA-derived zone) was not met.
- The 0 realized P&L MUST NOT be interpreted as breakeven strategy performance, profit, or robust risk control. Only a few days were tested and the indicator is still not historical-gap replay complete.
- There are `TP2_NO_FILL` observations at indicator level: those are NOT profitable fills.

## Model methodology
- The original indicator/EA never placed orders. Entry requires strict tick time after signal and executable quote entering zone; BUY ASK and SELL BID.
- One position per symbol; lot rounded down to broker minimum/step; a below-minimum-lot trade is skipped.
- Synthetic unit test for stop behavior, minimum lot and repeat-safe checkpoint: https://github.com/ayabenz/mt5/actions/runs/52443850920 .
- Risk up to 1% per position; daily 3% and peak 10% conservative *pre-trade* limits and floating-equity closures. Drawdown thresholds cannot be guaranteed against price gaps, slippage, or broker execution.
- OrderCalcProfit sampled once for 1.0 price unit per lot to estimate profit conversion; this is not dynamic OrderCalcProfit per trade. Margin execution and currency-conversion drift need separate parity checks.
- Slippage parameter set to 0.02; commission_per_lot=0 in this pilot. Zero commission is a provisional best-case assumption, not verified broker pricing.

## Incomplete gates
1. P0 OnCalculate does not backfill skipped M5 bars. A separate M5 tick-derived OHLC audit was added for subsequent runs; it does not reconstruct omitted strategy signals.
2. Offline replay checkpoint exists, but original indicator state is not yet restart-safe. Opt-in research variant `XAUUSD_MTF_V5_7_P1_Persistent.mq5` is under compiler/restart validation.
3. Native MT5 OrderCalcProfit/OrderCalcMargin parity with real fills not demonstrated.
4. No full training-month result yet. Do not use untouched 2026-02 through 2026-11 holdout for optimization.

## Direction for next experiments
- Complete full March-2025 training tick replay (workflow `.github/workflows/v57-exness-p1-month.yml`).
- Investigate the source-level mismatch: MAIN may be activated while executable quote is well outside the EMA-centered entry zone, with no later touch.
- Compare strict zone fill versus alternate entry assumptions only as separate labelled *hypotheses* on training data. Do not silently treat signal activation as filled entry.
