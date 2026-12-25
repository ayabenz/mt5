# Strategy 1 — User-requested risk sensitivity: 2% per trade and daily DD 5%

Date: 2026-12-25. Development branch: `ea-ci`. Original trading EA and `main` untouched; no demo/live orders.

## Parameters and scope

Research-only EA `src/XAUUSD_HistData_Scalper_Risk2_DD5.mq5` cloned from the original frozen `src/XAUUSD_HistData_Scalper_IDR18000.mq5`. Changes: `RiskPercent=2.0`, maximum input risk bound `<=2.0`; `DailyDDPercent=5.0`, maximum daily input bound `<=5.0`; `MaxDDPercent=10.0` **unchanged**, RR=2, SL=1.5 ATR, BE/trailing, spread <=0.50, one position/symbol, OrderCalcProfit, conservative fixed USDIDR=18,000 risk loss bound, historical state persistence. All signal/entry/exit logic unchanged. Distinct Magic 26122215 maintains position isolation.

`configs/histdata_risk2_dd5.set` pins exact risk assumptions, with an explicit **technical-only** `AllowTesterWithoutNews=true` exemption; historical high-impact USD news exclusion is **not independently tested**. `diagnostics/run-xs1-risk2-dd5.ps1` validates all risk bounds, custom symbol data, compiler outputs and tester reports. `.github/workflows/xs1-risk2-dd5-training.yml` performs identical-data paired testing and uploads sanitized reports.

## Verified same-data backtest

GitHub Actions: https://github.com/ayabenz/mt5/actions/runs/51728740267, both Windows MetaEditor/MT5 training jobs and independent comparator **SUCCESS**; exactly **17,123,261 processed ticks and 16,804 tester M5 bars** in both runs. Continuous February 1–April 30, 2025 training, one equity path per variant, account deposit IDR 6,000,000.

| Metric | Baseline 1% order / daily DD 3% | Research 2% order / daily DD 5% |
|---|---:|---:|
| Trades | 59 | 43 |
| Net P/L IDR | -498,428.15 | -377,882.04 |
| Profit Factor | 0.64 | 0.79 |
| Maximum equity DD | 9.98% | 9.93% |
| Hard research overall DD input | 10% | 10% |
| Reward-risk target | 1:2 | 1:2 |

**Interpretation:** New variant lost fewer IDR on this one contiguous training window but remains net negative. Executed trade count also changed through position/risk-lock path dependence, so this is *not* equivalent to merely multiplying baseline profits/losses by two. This test cannot establish generalizable improvement. Both equity drawdowns approach the 10% maximum target. Practical realized drawdown can exceed nominal EA threshold due to price jumps, commissions or fills; DD input does not guarantee a hard bound.

## Findings and decision

- **Research variant created and tested, not promoted to production.**
- Raising per-order risk and daily loss allowance may result in larger loss streaks; no evidence the original strategy has profitable expectancy or meets the aspirational +1% daily equity target.
- No untouched validation (May 2025–Jan 2026) or holdout (Feb–Nov 2026) was used for optimization.
- Maintain both variants for further fixed-training comparison, ideally complete contiguous training then out-of-sample, plus USD news and execution cost assessment.
- Original 1% / daily 3% remains default baseline and live-capable EA is not changed. No merge to `main`, no broker trading.

Files:
- `src/XAUUSD_HistData_Scalper_Risk2_DD5.mq5`
- `configs/histdata_risk2_dd5.set`
- `diagnostics/run-xs1-risk2-dd5.ps1`
- `.github/workflows/xs1-risk2-dd5-training.yml`

An initial workflow failed in a PowerShell syntax validation step due to accidentally duplicated runner content. The runner was regenerated from the audited baseline; the succeeding workflow is fully green. There was **no** failed MT5 backtest due to this initial CI syntax error.
