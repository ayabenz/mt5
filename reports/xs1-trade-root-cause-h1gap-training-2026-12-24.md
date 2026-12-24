# XAUUSD Strategy 1 — trade-level root-cause and single H1 trend-filter experiment

Date: 2026-12-24. Branch: `ea-ci`. No merge to `main`, no live or demo order deployment.

## Validated trade-level baseline: March 2025

Audit source: https://github.com/ayabenz/mt5/actions/runs/51573088789

- Instrumented separate copy `src/XAUUSD_HistData_Scalper_TradeAudit.mq5` emitted anonymized per-exit deal data including signal RSI, ATR, initial spread, H1/M15 EMA gaps, pullback, candle range, SL distance, lot, duration, SL-modification counts, and exit reason. Compiler passed and tester parity matched original full-history **5,129,028 ticks, 5,532 bars, 30 trades, -IDR 337,738.21 net**.
- 25 BUY trades totaled **-IDR 149,091.39** in exit deal P/L; 5 SELL trades totaled **-IDR 188,646.82**. The five SELLs all lost in this small sample.
- 16 trades never received a BE/trailing SL change and all lost, totaling **-IDR 701,471.34**. The remaining 14 had at least one SL change and totaled +IDR 363,733.13. **This is selection, not evidence that BE/trailing caused profit**: modifications occur only after favorable movement.
- 7 trades had |H1 EMA20-EMA50| <= 1×M5 ATR, with approximately -IDR 256,601 in exit deal P/L. This motivated an explicitly exploratory, not optimized, threshold fixed at 1× ATR.

## Validated baseline audit: October–December 2024 (contiguous)

Independent baseline Strategy Tester: https://github.com/ayabenz/mt5/actions/runs/51574257926
Instrumented per-trade audit: https://github.com/ayabenz/mt5/actions/runs/51574949163

- Test source: **16,421,720 ticks, 17,555 M5 bars**, 70 trades, and reported Strategy Tester net **-IDR 595,447.33**, PF 0.57, max equity DD **9.96%** (near maximum permitted 10%).
- In 70 recorded closing deals, 53 BUY deals showed -IDR 236,160.89 exit-deal P/L, and 17 SELL deals -IDR 355,106.86.
- 37 closed deals had no BE/trailing modification, all losing: exit-deal P/L roughly **-IDR 1,387,087.87**. The 33 modified deals were positive in aggregate. Do **not** infer that increasing BE aggressiveness would help: this is conditional on the price first moving favorably.
- **Reconciliation gap:** sum of closing-deal profits is **-IDR 591,267.75**, while official MT5 Strategy Tester total net profit is **-IDR 595,447.33**; difference about **IDR 4,179.58**. Trade audit currently records exit-deal profit/commission/swap only and is not a complete all-deal cash ledger. Do not use its sum as the audited net profit. Root cause of this difference (e.g. entry-side costs or other deal charges) remains unverified.

## Fixed-hypothesis H1-gap candidate (no change in other parameters)

EA: `src/XAUUSD_HistData_Scalper_H1Gap.mq5`; input `MinH1GapATR=1.0`, checked on completed H1 and M5 bars. Baseline remains `src/XAUUSD_HistData_Scalper_IDR18000.mq5`.

All tests were in TRAINING, with fixed USDIDR risk bound 18,000, 1% equity risk, RR 1:2, spread max 0.50, SL=1.5 ATR, daily DD 3%, overall DD 10%, and technical-only historical news exemption.

| Period | Baseline trades | Baseline net IDR | Baseline PF | H1-gap trades | H1-gap net IDR | H1-gap PF |
|---|---:|---:|---:|---:|---:|---:|
| Feb 2025 | 27 | -103,626.30 | 0.84 | 21 | +47,197.24 | 1.10 |
| Mar 2025 | 30 | -337,738.21 | 0.52 | 23 | -81,136.85 | 0.82 |
| Apr 2025 | 1 | +38,211.11 | Uninformative | 1 | +38,211.11 | Uninformative |
| **Contiguous Oct–Dec 2024** | **70** | **-595,447.33** | **0.57** | **87** | **-584,273.34** | **0.69** |

Evidence:
- Three monthly training candidate jobs: https://github.com/ayabenz/mt5/actions/runs/51573808587
- Contiguous Q4 2024 baseline-vs-candidate independent same-tick jobs and comparator: https://github.com/ayabenz/mt5/actions/runs/51574257926
- Q4 candidate max equity DD **9.91%**, baseline **9.96%**. Q4 improvement was only **IDR 11,173.99** on roughly IDR 0.6 million drawdown.

## Engineering verdict

**Reject candidate promotion.** The H1-gap filter reduced losses for Feb and Mar 2025, but its Q4 contiguous results remain substantially negative and near maximum equity DD. Increasing the number of trades from 70 to 87 in Q4 is possible because rejected entries free capacity for other entries; a stricter filter does not imply fewer total executed trades.

No strategy, original risk parameters or full HistData dataset was changed. No untouched validation (May 2025–Jan 2026) or holdout (Feb–Nov 2026) used for candidate selection.

## Next engineering issue

1. Complete **full-trade cash reconciliation** (all entry and exit deal commissions, swap, adjustments) before judging normalized R-multiples and execution costs.
2. Analyze adverse excursion / favorable excursion before SL, normalized to initial ATR and R. This distinguishes immediate invalid entry from trade-management exits; do not infer from no-BE signal alone.
3. Choose a **single falsifiable entry-quality hypothesis** with a predeclared test and minimum-sample criterion; do not tune on validation or holdout. Continue baseline until evidence merits a separate development candidate.
4. Maintain fail-closed risks, 1% equity/order, 3% daily DD, 10% maximum DD and fixed USDIDR 18,000 *risk bound*, which is not guaranteed equivalent to MT5 tester settlement.

**Status:** Research instrumentation and tests validated. Strategy's robustness and profitability **not demonstrated**.
