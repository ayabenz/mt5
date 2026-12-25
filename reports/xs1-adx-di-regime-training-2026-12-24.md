# XAUUSD Strategy 1 — ADX and ADX+DI closed-M15 regime ablation

Date: 2026-12-24. Branch `ea-ci`. Technical-only **training** backtests with HistData custom symbol, no untouched validation/holdout use.

## Motivation and predeclared hypotheses

Trade-level evidence from 70 Q4 2024 deals suggested many entries fail to produce favorable movement; simply stacking FVG/Fibonacci/Golden Cross, H1 EMA gap or two-bar confirmation did not prove robust. Regime alternatives were tested with one fixed off-the-shelf market-strength threshold and then a separate direction-consistency hypothesis.

1. `src/XAUUSD_HistData_Scalper_ADXRegime.mq5`: require ADX(14) M15 **>=25** on last completed M15 candle. EMA20/50 M5/M15/H1 trend and M5 RSI gates otherwise unchanged.
2. `src/XAUUSD_HistData_Scalper_ADXDI.mq5`: same completed M15 ADX>=25 **plus** +DI > -DI for BUY or -DI > +DI for SELL. MQL5 iADX buffers 0/1/2 used only at shift=1.
3. Original control: `src/XAUUSD_HistData_Scalper_IDR18000.mq5` unchanged.

Identical controls: max risk 1% equity/trade, max daily DD 3%, max overall DD 10%, RR=1:2, SL=1.5 ATR, spread max 0.50, BE/trailing, one position/symbol. Conservative USDIDR risk conversion bound = 18,000; MT5 tester internal P/L settlement may differ. `AllowTesterWithoutNews=true` is **explicitly technical-only**, NOT a historical news-tested strategy.

## Verified tester comparisons

Both comparison workflows compiled EAs on Windows MetaEditor with 0 errors, tested same HistData tick/bar inputs and their automatic comparators succeeded.

ADX experiment: https://github.com/ayabenz/mt5/actions/runs/51592964631

| Period | Baseline trades | Baseline P/L IDR | Baseline PF | Baseline max DD | ADX trades | ADX P/L IDR | ADX PF | ADX max DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Feb 2025 | 27 | -103,626.30 | 0.84 | 6.26% | 12 | **+2,547.83** | 1.01 | 4.13% |
| Contiguous Q4 2024 | 70 | -595,447.33 | 0.57 | 9.96% | 92 | -588,819.57 | 0.72 | **10.01%** |

ADX+DI experiment: https://github.com/ayabenz/mt5/actions/runs/51593653938

| Period | Baseline trades | Baseline P/L IDR | Baseline PF | Baseline max DD | ADX+DI trades | ADX+DI P/L IDR | ADX+DI PF | ADX+DI max DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Feb 2025 | 27 | -103,626.30 | 0.84 | 6.26% | 12 | -145,063.62 | 0.57 | 4.96% |
| Contiguous Q4 2024 | 70 | -595,447.33 | 0.57 | 9.96% | 81 | -585,575.77 | 0.69 | **10.06%** |

For ADX, February *nominally* positive in just 12 trades, far below PF>=1.5 and 300-trade goals. Both candidate modes **exceed the project's 10% maximum equity DD ceiling** in Q4 2024, and both continue to lose over the Q4 training quarter. The drawdown lock cannot guarantee actual peak-to-valley drawdown never exceeds the threshold because loss/slippage/fills can occur between checks.

## Decision

**Neither candidate is promoted.** One profitable February ADX slice is insufficient evidence of profitable or stable trading, and target **+1% net/day** is not attained. Preserve the original EA and all data.

**Research next:** Measure the distribution of daily net equity returns, exposure, and completed-bar market regimes across the full contiguous training period. Define a replacement entry model independently, then compare using identical equity curves, total trades, realistic fees, and full-snapshot parity before validation. Stop selecting indicators based solely on one sample's profit.

New files:
- `src/XAUUSD_HistData_Scalper_ADXRegime.mq5`
- `src/XAUUSD_HistData_Scalper_ADXDI.mq5`
- `diagnostics/run-xs1-adx-regime.ps1`
- `diagnostics/run-xs1-adx-di.ps1`
- `.github/workflows/xs1-adx-regime-training.yml`
- `.github/workflows/xs1-adx-di-training.yml`

No change to `main`. No actual profit or forward-testing claim.
