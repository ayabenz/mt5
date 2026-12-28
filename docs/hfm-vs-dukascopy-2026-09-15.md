# XAUUSD HFM Demo4 vs Dukascopy: direct tick-feed comparison (15 September 2026)

**Verified workflow:** [GitHub Actions #52345607467](https://github.com/ayabenz/mt5/actions/runs/52345607467), success, isolated branch `feature/dukascopy-mt5-cache`. Nontrading comparison; unchanged `main`, `ea-ci`, and original EA.

## Data provenance

- **HFM:** Original native 202609 MT5 `.tkc` restored from private Google Drive with SHA-256-verified manifest, initial archive 15,718,746 bytes and SHA-256 `ac39737dfc0e2a3e1da8f76c1c38b965843246b11635e5895cab39d588cc5166`. A dedicated MQL5 script invoked `CopyTicksRange` on 15 September 2026 in **HFM broker server time**, observing **289,432 ticks across 1,380 minutes**, zero invalid Bid/Ask, and exactly the same SHA-256 hash after terminal shutdown. Network supplementation cannot be ruled out solely from unchanged TKC bytes.
- **Dukascopy:** Original tick Bid/Ask downloaded by `dukascopy-node@1.52.0` for **2026-09-15 UTC**. SHA-256 `f828133f98061c440f8f1b9a14524e17fec4b5376631b6f4531dc6b7ac8fdc56`, **361,160 source ticks across 1,380 minutes**.
- The HFM server-time offset was **inferred** by minimizing median absolute differences in aligned 1-minute Bid price changes among possible whole-hour offsets. The best relative fit was **HFM server = UTC+3**, with fit score 0.134 versus runner-up 0.975. This is inferred from market data, not a definitive broker timezone metadata verification. It yields **1,260 exact paired minute timestamps** (the unmatched 120 minutes are day-boundary effects, not necessarily missing quotes).
- All comparisons below are limited to those 1,260 paired minutes. Tick-count comparison uses those same minutes, not full-day totals across different timezone windows.

## Observed synchronized spreads and price quotations

Spread = Ask Close minus Bid Close in USD per troy ounce, at the final tick in a minute. These are not executed fills, historical commissions or MT5 tester-generated ticks.

| Spread | HFM | Dukascopy |
|---|---:|---:|
| Median | **0.340** | **0.607** |
| P90 | 0.360 | 0.700 |
| P95 | 0.410 | 0.720 |
| P99 | 0.450 | 0.815 |

Median HFM spread was **approximately 44.0% lower** than Dukascopy on this single date. Median **absolute** source-to-source quote differences were **0.155 USD/oz for Bid Close** and **0.155 USD/oz for Ask Close**. Median absolute spread difference was **0.257 USD/oz**. These cannot be converted into real fill error without broker account execution data.

Tick counts for synchronized minutes: HFM **275,091**, Dukascopy **355,726**, HFM/Dukascopy ratio **0.7733** (about 22.7% fewer HFM quote events).

### Eligibility under example maximum spread filters

Percentage below describes **paired minutes** meeting a hypothetical spread threshold, **not raw EA signals, accepted orders or trades**. Based on exact source minute Ask/Bid close difference, with 1e-9 numerical tolerance:

| Max spread (USD/oz) | HFM paired minutes | Dukascopy paired minutes |
|---|---:|---:|
| 0.30 | 0 / 1,260 (0.0%) | 8 / 1,260 (0.6%) |
| 0.40 | 1,190 / 1,260 (94.4%) | 34 / 1,260 (2.7%) |
| 0.50 | 1,259 / 1,260 (99.9%) | 168 / 1,260 (13.3%) |
| 0.70 | 1,260 / 1,260 (100%) | 1,166 / 1,260 (92.5%) |

These differences are **extremely material to EA `MaxSpreadPrice` filtering**. Yet a larger eligible-minute fraction is not a trading profit claim. Tester spread at actual entry/signal timestamps may differ from minute closing spread, and execution-path/drawdown protection may change the sequence.

### Candle-price alignment

- **92.86%** of paired M1 candle directions (Bid Close vs Bid Open) agree, i.e. about **7.14% disagree**.
- **96.03%** of **252 complete paired M5 candles** agree on Bid Open-to-Close direction; around **3.97% disagree**. Median M5 Bid Close absolute difference **0.135 USD/oz**, median magnitude of difference between M5 open-to-close price changes **0.160 USD/oz**.
- The matched-day candles are largely directionally similar but not interchangeable for EMA/RSI/pullback, SL/TP/trailing and intraminute execution.
- All candle calculations above are derived from *observed source tick quote minute summaries* and aligned in UTC. No synthesized real-tick path was created.

## Interpretation and limitations

This one-day sample provides **strong evidence of material feed-specific spread and tick-density differences**, especially with `MaxSpreadPrice=0.30`. It does **not** establish that the entire June–November 2026 HFM historical period is similar. A multi-date or multi-month cross-vendor audit must precede parameter changes, and the account type (spread/commission) must be documented.

The prior March 2024 controlled tester comparison (real Dukascopy tick vs its own synthetic M1 OHLC) is **not** a direct broker comparison; do not combine its profit figures with the current HFM-vs-Dukascopy observational study.

No EA backtest was executed in this comparison. We have not established broker fills, historical news filter coverage, commission, swap or slippage parity. Account live-trading readiness remains blocked; 2026 was already inspected and is not untouched holdout.

## Reproduce

- `.github/workflows/hfm-vs-dukascopy-feed.yml`
- `diagnostics/HFM_Dukascopy_Tick_Compare.mq5`
- `diagnostics/run-hfm-dukascopy-tick-compare.ps1`
- `research/dukascopy/compare-hfm-feed.py`
- Audited Actions artifact: `xauusd-hfm-versus-dukascopy-comparison-52345607467` (JSON summary).
- Source minutely summaries and SHA256 provenance are separate artifacts `hfm-vendor-sample-52345607467` and `duka-vendor-sample-52345607467`. No broker credentials or complete raw tick files are exposed.
