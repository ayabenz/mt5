# Strategy 1 — session regime and two-bar pullback confirmation audit

Date: 2026-12-24. Branch: `ea-ci`. No `main` merge, no live trading, no EA baseline changes.

## Root-cause hypothesis

From 70 fully reconciled baseline Q4 2024 trades: entry hour 18–20 (broker server time) 34 positions / net **-IDR 437,227.53**; entry hour 08–17, 36 positions / **-IDR 158,219.80**. Source is `XS1_TRADE_TRACE_V2` audit via https://github.com/ayabenz/mt5/actions/runs/51576803147 . This is *observational*, not a causal filter or an ex-ante profitable system.

### Fixed session-cutoff test

No EA source logic altered. `configs/histdata_session_end18.set` changes only `UseSession=true`, `SessionStartHour=8`, `SessionEndHour=18` relative to baseline server window 08–21. Positions held past 18 remain managed normally, including Stop Loss, Take Profit, break-even, trailing and drawdown protection. All other parameters and data unchanged.

| Training window | Baseline trades | Baseline P/L IDR | Baseline PF | Baseline Max equity DD | End18 trades | End18 P/L IDR | End18 PF | End18 DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Contiguous Q4 2024 | 70 | -595,447.33 | 0.57 | 9.96% | 100 | -387,410.59 | 0.81 | 8.32% |
| February 2025 | 27 | -103,626.30 | 0.84 | 6.26% | 20 | -173,468.95 | 0.68 | 6.68% |
| March 2025 | 30 | -337,738.21 | 0.52 | 7.13% | 16 | -139,177.34 | 0.61 | 4.41% |

Reference workflows:
- Q4 and February: https://github.com/ayabenz/mt5/actions/runs/51589686096 — all 4 tester jobs and source-tick comparison **SUCCESS**.
- March: https://github.com/ayabenz/mt5/actions/runs/51590226155 — both tester jobs and comparator **SUCCESS**.

**Decision: not promoted.** A filter that improved Q4 and March losses worsened February and has net negative P/L in all three. A restricted window can increase executed trade count on some periods due to the one-position-per-symbol constraint and subsequent opportunity changes; do not treat all excluded Q4 trades as mechanically removable from baseline P/L.

### Two-closed-candle pullback breakout confirmation

A separate EA `src/XAUUSD_HistData_Scalper_PullbackConfirm.mq5` changes only entry timing:

- H1/M15/M5 completed-bar EMA20/50 trend confirmation and M5 RSI thresholds unchanged.
- Previous completed M5 candle (shift 2) must have touched EMA20 as pullback.
- Most recent completed M5 candle (shift 1) must close above previous pullback high for BUY or below its low for SELL, with matching candle direction and EMA/RSI.
- No unfinished candles, ZigZag future pivots, repainting or look-ahead.
- Risk 1% equity, daily DD 3%, max DD 10%, ATR stop 1.5, RR 2, max spread 0.50, USDIDR 18,000 risk bound, original BE/trailing.

| Training window | Baseline trades | Baseline net IDR | Baseline PF | Confirm trades | Confirm net IDR | Confirm PF | Confirm max DD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Contiguous Q4 2024 | 70 | -595,447.33 | 0.57 | 29 | -595,925.83 | 0.24 | 9.96% |
| February 2025 | 27 | -103,626.30 | 0.84 | 33 | -164,256.70 | 0.74 | 8.02% |

Evidence: https://github.com/ayabenz/mt5/actions/runs/51590938073 — all four MetaEditor+MT5 tests and comparison job **SUCCESS**, input source ticks matched.

**Decision: reject confirmation variant**. It fails on both independently compared training windows. Its lower trade count in Q4 reflects entry gating, but not improved trading edge.

## Original strategy vs 1% net daily target

Neither candidate achieves stable positive monthly P/L, let alone >=1% *net equity* per trading day. No claim of profitability is justified. The 1% daily figure is an aspirational evaluation target; risk remains capped at 1% equity/order with 3% daily DD and 10% maximum DD.

## Research integrity and next stage

1. Freeze this candidate family: FVG/Fibonacci/GoldenCross (previously rejected), H1 gap, signal-candle ATR, session end18, two-bar confirmation.
2. Collect daily realized and mark-to-market equity attribution and classify **market regime** from *only* features known before each trade. Use no forward labels as filters.
3. Predeclare one falsifiable replacement entry hypothesis and verify it on multiple contiguous training windows with >=300 trade goal before validation. Avoid continually optimizing filters to a specific loss slice.
4. Leave May 2025–Jan 2026 validation and Feb–Nov 2026 untouched holdout unused until a locked training candidate exists.
5. Technical-only tester news exemption remains; missing real broker commissions, historical FX settlement, HFM slippage and live forward data are outstanding.

No successful optimization of profitability was observed in this iteration. The baseline EA remains unchanged.
