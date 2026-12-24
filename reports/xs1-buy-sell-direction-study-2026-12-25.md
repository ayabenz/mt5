# XAUUSD Strategy 1 direction-isolation diagnostic — completed February and Q4 training

Development branch: `ea-ci`. No main merge or actual trading.

Hypothesis: Previous per-deal attribution suggested SELL losses dominate; test **BUY-only** and **SELL-only** as separate EA runs, compared with identical entry/exit baseline. Controls: original EMA20/50 (M5/M15/H1), RSI14 M5, ATR14 M5; SL 1.5 ATR, RR=1:2, original BE/trailing, 1% risk/order, 3% daily DD, 10% total DD, spread max 0.50, fixed USDIDR=18000 as risk bound only. Entry source `src/XAUUSD_HistData_Scalper_DirectionStudy.mq5` derives unchanged baseline with exactly one `DirectionMode` filter; `DirectionMode=0` required to reproduce original result before interpreting tests. Technical-only historical news exemption remains.

**Verified CI**: https://github.com/ayabenz/mt5/actions/runs/51638168554 — six MetaEditor/MT5 jobs and comparator **SUCCESS**, exact baseline parity and same HistData processed tick/bar counts.

| Training | Mode | Trades | Net IDR | Profit factor | Max equity DD |
|---|---|---:|---:|---:|---:|
| Feb 2025 | Baseline both | 27 | -103,626.30 | 0.84 | 6.26% |
| Feb 2025 | BUY-only | 22 | -74,880.59 | 0.85 | 5.43% |
| Feb 2025 | SELL-only | 5 | -28,745.71 | 0.77 | 2.83% |
| Contiguous Q4 2024 | Baseline both | 70 | -595,447.33 | 0.57 | 9.96% |
| Contiguous Q4 2024 | BUY-only | 85 | -556,868.08 | 0.67 | **10.01%** |
| Contiguous Q4 2024 | SELL-only | 56 | -595,026.98 | 0.57 | 9.95% |

- February market: 5,516,739 ticks / 5,226 tester M5 bars.
- Q4 market: 16,421,720 ticks / 17,555 tester M5 bars.
- BUY-only Q4 has **85 trades vs original 70**, because rejected SELL opportunities free one-position capacity and alter equity locks. Do not subtract direction-specific returns from baseline to predict counterfactual.
- Q4 BUY-only **breaches** <=10% equity DD research limit.
- Every variant is unprofitable in both selected training tests. Filter direction alone cannot repair original strategy.

## Decision

**Reject both BUY-only and SELL-only promotion.** No evidence supports target +1% net per trading day; initial 1% risk and 3/10% DD remain unchanged. No untouched validation or holdout used to tune thresholds. EA baseline unchanged.

Files: `src/XAUUSD_HistData_Scalper_DirectionStudy.mq5`, `configs/histdata_direction_{both,buy,sell}.set`, `diagnostics/run-xs1-direction-study.ps1`, `.github/workflows/xs1-direction-study-training.yml`.

## Research next

Further single-indicator threshold search is unlikely to demonstrate robust expectancy. Build a non-trading, no-order daily-signal and daily-equity exposure diagnostic to separate frequency of setups from executed trades, regime and liquidity costs. From this evidence, predeclare a genuinely different trading hypothesis on a contiguous training period, not by cherry-picking a positive month. Monitor market days with no signal and compare equity daily %; defer validation and untouched holdout.
