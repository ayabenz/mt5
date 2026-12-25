# XAUUSD Strategy 1 — H1/H4 confirmation for daily M1/M5 research

Date: 2026-12-24. Development branch: `ea-ci`. No merge to `main`; no live trading or demo account orders.

## Question

Can H4/H1 be restored for market regime and directional confirmation while M1/M5 continue searching for trading opportunities every active session?

**Yes technically, but the two tested models have not shown positive expectancy.** Daily signal scanning is not the same as daily profit or a requirement to open daily positions.

## Implemented (research only)

- `src/XAUUSD_HistData_Scalper_M1_H4Lab.mq5` derives from the already tested unprofitable M1 entry research candidate, preserving M1 completed-candle pullback and M1 RSI, M5/M15 completed EMA trend and M5 ATR stops.
- `HigherTFMode=1` (**strict**) requires completed H1 and H4 EMA20>EMA50 for BUY (both reversed for SELL).
- `HigherTFMode=2` (**adaptive**) requires completed H1 trend alignment and **vetoes** only a strongly opposed H4 trend (EMA20/50 gap at least 0.25×H4 ATR14); H4 neutral/opposed weakly is allowed. The threshold is fixed, not tuned.
- H1/H4 and all entry indicators use shift=1, never unfinished bars.
- Entry-risk budget max 1% equity; daily DD lock 3%, total DD lock 10%; SL 1.5×M5 ATR, RR 1:2; spread price limit 0.50, one position/symbol, margin and `OrderCalcProfit` checks, fixed USDIDR=18000 as research risk bound only. This is **not** verified fixed rate settlement.
- `AllowTesterWithoutNews=true` used for explicitly technical-only historical tests; high-impact USD news filter **not validated** in tester.

Separate files:
- `configs/histdata_m1_h4_strict.set`
- `configs/histdata_m1_h4_adaptive.set`
- `diagnostics/run-xs1-m1-h4.ps1`
- `.github/workflows/xs1-m1-h4-regime-training.yml`

## Backtest evidence

GitHub Actions: https://github.com/ayabenz/mt5/actions/runs/51598806495 — six separate MetaEditor/MT5 Windows jobs plus independent market input comparison **SUCCESS**. Both source tick and bar counts identical per paired period.

| Training period | Mode | Trades | Net P/L IDR | Profit factor | Max equity DD |
|---|---|---:|---:|---:|---:|
| February 2025 | Original M1 no H1/H4 | 40 | -358,132.53 | 0.64 | 10.02% |
| February 2025 | H1/H4 strict | 46 | -98,099.35 | 0.90 | 6.75% |
| February 2025 | H1/H4 adaptive | 46 | -98,099.35 | 0.90 | 6.75% |
| Contiguous Q4 2024 | Original M1 no H1/H4 | 36 | -597,166.33 | 0.31 | 9.99% |
| Contiguous Q4 2024 | H1/H4 strict | 39 | -560,716.60 | 0.40 | 10.00% |
| Contiguous Q4 2024 | H1/H4 adaptive | 28 | -560,829.43 | 0.27 | 10.00% |

- February: 5,516,739 processed ticks, 5,226 M5 tester bars across variants.
- Q4: 16,421,720 processed ticks, 17,555 M5 tester bars across variants.
- Filter effects on **executed trade count are not monotone**: positions filtered early free the single-position slot, change equity locks and enable other later entries.
- The two H1/H4 modes were identical in February; no evidence one is preferable from that month. Adaptive has weaker PF in Q4.
- Both Q4 max drawdowns were reported as **10.00% rounded**, right at the risk limit; do not infer a mathematically guaranteed hard cap from that rounded number.

## Decision

**Do not promote either H1/H4 M1 EA to automated execution.** Both remain net negative and fail the original project target PF>=1.5, DD<=10%, 300+ trade evidence, and aspirational +1% net return every session. No use of validation May 2025–Jan 2026 or untouched holdout Feb–Nov 2026.

## Next implementation: signal-only M1/M5 scanner

To address daily market coverage without forcing losing positions, build an order-free, closed-bar scanner that:
1. Computes M1 and M5 raw setup counts per broker-server trading day with H1/H4 bias and M15 setup context.
2. Separates **candidate** signals, spread/session/news-qualified signals, and signals whose minimum tradable volume fits <=1% equity. Scanner must never send orders.
3. Outputs aggregate day coverage metrics including days with **zero** setups, not only days when a trade was found.
4. Eventually uses a candidate trading model to measure full-day net equity returns after historical fees/slippage and USD news filtering. Scanner activity **cannot establish trading profitability**.

Baseline `src/XAUUSD_HistData_Scalper_IDR18000.mq5` unchanged.
