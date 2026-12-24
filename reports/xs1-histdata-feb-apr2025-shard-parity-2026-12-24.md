# XAUUSD Strategy 1 — February and April 2025 shard parity audit

Date: 2026-12-24. Development branch: `ea-ci`. No merge to `main`, no live/demo orders.

## Method

Two **independent Windows GitHub Actions jobs** per month restored the same source state from checksum-verified HistData. One tested the **full native snapshot**, the other built a date-range shard then restored **only the shard** before running the same MT5 EA, using `scripts/histdata-range-shard.ps1`, `diagnostics/run-histdata-idr18000-range.ps1`, and `src/XAUUSD_HistData_Scalper_IDR18000.mq5`.

Both ran technical-only training backtests with risk 1%, fixed USD/IDR 18,000 *risk guard* (not forced MT5 P/L conversion), RR 1:2, max spread 0.50, simulated account IDR 6,000,000, and `Model=4`. **Historical news was exempted explicitly** and was not validated. Comparator checked equal bars, ticks, deals/trades, net P/L, Profit Factor, and maximal equity drawdown exactly as returned by the sanitized MT5 report.

## Verified February

Independent full-versus-shard proof: https://github.com/ayabenz/mt5/actions/runs/51570479205

- Date range: 2025-02-01 to 2025-02-28.
- Source files: January 2025 tick warmup, February 2025 ticks, 2025 bar .hcc, and tick index (four native files).
- Shard compressed ZIP size: 49,534,060 bytes.
- Full and shard: **5,516,739 ticks**, **5,226 M5 bars**, **27 trades**, net **-IDR 103,626.30**, PF **0.84**, maximal equity drawdown **6.26%**.
- Independent comparator job: **SUCCESS**.

## Verified March (previous proof)

Generic full-source trial https://github.com/ayabenz/mt5/actions/runs/51564640810 and warm shard https://github.com/ayabenz/mt5/actions/runs/51565133305.

- 5,129,028 ticks, 5,532 M5 bars, 30 trades, net -IDR 337,738.21.
- Source parity and SHA256-pinned warm cache passed.

## Verified April

Independent full-versus-shard proof: https://github.com/ayabenz/mt5/actions/runs/51571208131

- Date range: 2025-04-01 to 2025-04-30.
- Source files: March 2025 tick warmup, April 2025 ticks, 2025 bar .hcc, tick index (four native files).
- Shard compressed ZIP size: 51,993,494 bytes.
- Full and shard: **5,919,077 ticks**, **5,518 M5 bars**, **1 trade**, net **+IDR 38,211.11**, PF as reported **0.00** (not a meaningful standalone estimate with 1 trade), maximal equity drawdown **0.62%**.
- Independent comparator job: **SUCCESS**.

## Regression protection

`.github/workflows/xs1-histdata-range-backtest.yml` now fails closed if the pinned benchmark of **exactly** February, March, or April 2025 deviates in ticks, bars, trades, or net P/L. Latest proof with updated assertions: https://github.com/ayabenz/mt5/actions/runs/51571684197 — **SUCCESS**.

For any **other** date window, the generic workflow reports `full_snapshot_parity_verified=false`; it must undergo independent full-versus-shard comparison before claiming data completeness or identical tester behavior.

## Limitations

- A one-month prior warmup is proven only for the above EA and month windows. Other windows, year boundaries, and alternative strategy settings may require different history.
- This confirms **backtest consistency across restored storage layouts**, not that the underlying HistData tick feed has complete market coverage or represents HFM executions.
- Fixed USD/IDR=18,000 is a risk-bound assumption; MT5 tester settlement P/L conversion and real costs still require verification.
- No optimization of EA strategy or touching validation / untouched holdout; results are not evidence of profitability.
