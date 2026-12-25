# XAUUSD Strategy 1: cost reconciliation, adverse excursion and January 2025 independent candidate test

Branch: `ea-ci`. Dated December 24, 2026. All tests are HISTDATA technical-only training backtests. No main merge, no real trading, no validation/holdout selection.

## Investor-requested performance target

User-defined aspirational target: +2% per day. **Not a guaranteed minimum, not an optimization stop condition, and not grounds to exceed 1% risk per trade / 3% daily DD / 10% maximum DD.** At a 1% equity risk budget and RR 1:2, a single clean 2R winner can gain roughly 2% before costs, but ordinary trading sessions may have zero or losing trades. The target must be evaluated on daily mark-to-market equity returns across all trading sessions, net of costs; exclude neither losing nor no-trade days. Annualized or compounded extrapolations are not evidence of attainable returns.

## Completed deal-level audit

Workflow: https://github.com/ayabenz/mt5/actions/runs/51576803147

Research EA: `src/XAUUSD_HistData_Scalper_TradeAudit_V2.mq5`. Transcript: `XS1_TRADE_TRACE_V2`. Structured parser: `diagnostics/extract-xs1-trades-v2.ps1`.

- OCT-DEC 2024: **70 trades, 16,421,720 ticks**, identical to source baseline.
- Full position deal accounting via `HistorySelectByPosition(DEAL_POSITION_ID)`: profit + commission + swap + fee across opening and closing deals. **Sum net = -IDR 595,447.33; official MT5 net = -IDR 595,447.33; gap IDR 0.00**.
- Q4 deal-level cost details: swap **-IDR 4,179.58**, separate commissions and fees **0.00** in this research tester. The existing zero commission setting does **not** establish real HFM live commission or slippage.
- Closed transactions: 53 BUY, net **-IDR 240,340.47**; 17 SELL, net **-IDR 355,106.86**.
- Observed MFE median **0.47082R** and MAE median **1.00094R**, measured on available MT5 tick callbacks and the final exit price. These are not guaranteed absolute tick maxima if events were missed.
- **37/70 trades did not achieve MFE >= 0.75R, and every one of these 37 deals lost**. Their combined official-position ledger net was around **-IDR 1,387,087.87**.
- 33 trades with MFE >= 0.75R had positive total net roughly **+IDR 791,640.54**. This is *post-entry realized price path segmentation*, not a valid trading filter available at the time of entry. Do not use MFE as an ex-ante predictive signal.
- For trades with observed MAE >= 0.75R, 38 cases generated approximately -IDR 1,316,096.49. Large adverse movement appears before favorable movement in many losers.
- Another 70-trade Q4 dataset has 63 exits with DEAL_REASON_SL, 6 with DEAL_REASON_TP and 1 with DEAL_REASON_EXPERT (EA-initiated closure), requiring continued review of protective exits and potential profit/stop asymmetry.
- Count of transactions and net parity passed in CI. Historical news exclusion remains explicit; $18,000 USDIDR is a *risk bound only*, not guaranteed MT5 P/L settlement FX.

## Experiment: high-range signal-candle guard

Single preselected candidate rule: reject an entry if the last **closed M5 candle** has `High-Low > 1.50 * ATR(14)`. Baseline risk and exit logic unchanged; reference and candidate compiled as distinct EAs.

Source: `src/XAUUSD_HistData_Scalper_CandleGuard.mq5`, `configs/histdata_candle_guard_150.set`. Default strategy baseline preserved.

**January 2025 independent training trial** (same tick file and same account simulation):
https://github.com/ayabenz/mt5/actions/runs/51578633044

| Metric | Fixed-rate baseline | Candle guard |
|---|---:|---:|
| Bars | 5,777 | 5,777 |
| Processed ticks | 5,475,678 | 5,475,678 |
| Trades | 34 | 35 |
| Net IDR | -559,893.46 | -559,884.23 |
| Profit factor | 0.27 | 0.25 |
| Max equity DD | 9.97% | 9.97% |

**Result: reject promotion.** Net improvement was IDR 9.23, below meaningful scale; PF declined and drawdown is nearly at the 10% limit. A stricter entry filter can lead to more executed trades because blocked entries free the one-position slot for later signals.

**October 2024–December 2024** H1 gap filter separately stayed unprofitable (PF 0.69, net -IDR 584,273.34, max DD 9.91%). Evidence: https://github.com/ayabenz/mt5/actions/runs/51574257926.

## Infrastructure observation

First attempt at January–March 2024 on two independent runners did not yield usable metrics: both tester reports were created, but the aggregate metrics validation failed, and tester log classification detected missing history. Details: https://github.com/ayabenz/mt5/actions/runs/51577848073. This is **not a strategy result** and should be investigated as a market-history completeness or tester-start issue, rather than calling it profit/loss. Source files were unchanged. Jan 2025 fallback produced real tick/bar metrics in both jobs.

## Research decision

No profitable, robust Strategy 1 identified in this iteration. Do **not** choose a configuration because a short training slice was profitable. Preserve the existing baseline; separate new hypotheses; measure per-session net returns, not only aggregate profit; require net PF >= 1.5 over a meaningful training sample (>=300 trades recommended), equity max DD <=10%, regime robustness, verified real-tick and broker cost assumptions, followed by frozen validation and untouched holdout. Backtests cannot guarantee 2% daily returns.

## Next audit candidate

Rather than another arbitrary threshold search, investigate: (a) large stop-out frequency, (b) whether the first favorable excursion can be predicted from fully closed M5/M15/H1 features at entry, (c) session/time and USD news exclusions, (d) zero real brokerage commission assumption and MT5 USDIDR conversion. Apply any new hypothesis in training only with a predeclared acceptance criterion.
