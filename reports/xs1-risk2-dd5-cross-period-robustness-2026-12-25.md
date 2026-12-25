# Strategy 1 risk2/DD5 robustness across two independent training windows

**Date:** 2026-12-25. **Branch:** `ea-ci`. No main merge, no live trading.

## Frozen intervention
- Only risk per trade changes from **1%** to **2% equity**; daily drawdown stop changes from **3%** to **5%**.
- **Maximum overall drawdown stop remains 10%**. Strategy 1 signals, ATR 1.5 stop, RR 1:2, BE/trailing, max spread 0.50, one active position, custom symbol, news-test exemption and fixed USDIDR 18,000 risk bound otherwise unchanged.
- Independent research EA: `src/XAUUSD_HistData_Scalper_Risk2_DD5.mq5`; original main EA retained.
- Both windows have checksum-pinned `XAUUSD_HISTDATA` market inputs; **tick and bar counts match per pair**.
- Historical high-impact USD news has NOT been tested independently (`AllowTesterWithoutNews=true` for research). Tick provider/cost slippage/commission and actual broker conversion limitations apply.

## Actual MT5 backtests

| Period, one continuous equity simulation per run | Variant | Ticks | Tester M5 bars | Trades | Net IDR | Profit factor | Maximum equity DD |
|---|---|---:|---:|---:|---:|---:|---:|
| Contiguous Feb–Apr 2025 | risk 1%, daily DD 3% | 17,123,261 | 16,804 | 59 | -498,428.15 | 0.64 | 9.98% |
| Contiguous Feb–Apr 2025 | risk 2%, daily DD 5% | 17,123,261 | 16,804 | 43 | -377,882.04 | 0.79 | 9.93% |
| Contiguous Q4 2024 | risk 1%, daily DD 3% | 16,421,720 | 17,555 | 70 | -595,447.33 | 0.57 | 9.96% |
| Contiguous Q4 2024 | risk 2%, daily DD 5% | 16,421,720 | 17,555 | 18 | -506,038.93 | 0.23 | 9.99% |

**Verified GitHub Actions**:
- https://github.com/ayabenz/mt5/actions/runs/51728740267 — two February–April MetaEditor/MT5 jobs and tick-input comparator SUCCESS.
- https://github.com/ayabenz/mt5/actions/runs/51729651710 — two Q4 MetaEditor/MT5 jobs and fail-closed baseline-parity comparator SUCCESS.

## Interpretation and decision
- **Fail** positive expectancy: both risk configurations lose net equity over both training windows; PF remains <1.
- Q4 risk2 PF of **0.23** is materially worse than baseline's **0.57**, despite slightly smaller nominal net loss; the much lower trade count (18 vs 70) comes from equity/path/position-lock interactions and cannot be construed as improved entry.
- Drawdowns of **9.93–9.99%** approach the **10%** cap, so more exposure cannot be justified from this research. Input drawdown stops cannot guarantee realized DD remains at/below a threshold when orders gap or fill at unfavorable prices.
- This result is a **risk sensitivity test**, NOT discovery of a profitable model, nor evidence of the aspirational +1% net equity/day.
- **No promotion** of the risk2 research candidate to the baseline or `main`; keep research branch code accessible. No holdout/validation was optimized.

## Concurrent XAUBot AI research
A separate independent three-month model classification audit completed SUCCESS:
https://github.com/ayabenz/mt5/actions/runs/51728944842.

Over nine within-month chronological folds (three each Feb, Mar, Apr 2025), weighted accuracies:
- Majority-class 53.1435%
- XGBoost 52.0258%
- XAUBot+causal SMC 52.0795%
- XAUBot+past-only filtered HMM 52.1977%

These evaluations reset training monthly, are **not** contiguous multi-month walk-forward, and overlapping 5-bar labels mean independent-sample statistical confidence cannot be inferred. No broker orders, trading P/L, or model profitable-edge evidence. The April 2025 data workflow https://github.com/ayabenz/mt5/actions/runs/51729341652 also completed SUCCESS. **Do not promote HMM/SMC as trade triggers.**

## Next engineering experiment
Stop increasing risk to salvage negative expectancy. Construct a **true contiguous cross-month walk-forward** study with frozen model features using February–April 2025 as training, then predeclare validation on a future month only after all feed consistency checks. Add separate tick-level entry/exit execution and historical USD high-impact news gating before comparing real net IDR and max drawdown to the MQL5 baseline. Do not overwrite original research reports or retune based on untouched holdout.
