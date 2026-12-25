# XAUBot AI — three independent training months, February–April 2025

**AUDIT CORRECTION (2026-12-25): APRIL NUMBERS BELOW SUPERSEDED PENDING A STRICT UTC CUTOFF RERUN.** April provider files end in UTC on May 1; May 2025 is our validation partition. Source-month membership alone was insufficient to prevent boundary leakage. The previous April run and cross-month aggregate must not be used to evaluate or select a strategy. Rerun workflow [April strict UTC cutoff](https://github.com/ayabenz/mt5/actions/runs/51729341652) is in progress; updated independent aggregate is required.


Prepared 2026-12-25; development branch `ea-ci`; no live/demo orders, no MQL5 EA strategy promotion.

## Verified historical sources and GitHub Actions runs

| Original HistData month | Drive ZIP SHA256 | ZIP bytes | Normalized tick rows | Fully closed M5 bid bars | Run |
|---|---|---:|---:|---:|---|
| Feb 2025 | `324884445f32fb0fa744d907416183c02b2f879cc4119722e5d9727cd01714b1` | 40,802,436 | 5,815,784 | 5,489 | https://github.com/ayabenz/mt5/actions/runs/51723070609 |
| Mar 2025 | `31fcb24f72fc30d702694c2026a795c654af1c60348e078af8c3cdbdd224381b` | 38,082,021 | 5,435,239 | 5,855 | https://github.com/ayabenz/mt5/actions/runs/51727873898 |
| Apr 2025 | `c4368263bc1b8a13f3b7a006f0a87f7924c06924ce656233f6da83dce9ee12a3` | 46,203,280 | 6,158,030 | 5,793 | https://github.com/ayabenz/mt5/actions/runs/51728143017 |

All three **SUCCESS** on Windows-independent Linux research CI, fetched one month per run from existing Google Drive under environment `hfm-demo-testing`. Verification included original Drive source ZIP SHA256, per-tick timestamp normalization, and source-month verification. The March/April original Drive manifest explicitly says **`all_rows_validated=false`, `coverage_complete=false`**: an authentic checksum and successfully parsed rows DO NOT constitute independent proof all market history is complete, nor HFM feed equivalence.

The source provider specifies EST fixed UTC−05 and month membership is based on its source timezone, so a source-month's UTC observations may extend into early next calendar month. This does NOT mean an untouched holdout was accessed: February–April 2025 are training; no May 2025–Jan 2026 validation data or Feb–Nov 2026 untouched holdout were trained/tuned.

## Fixed research models / no leakage guard

- XAUBot pinned source: `GifariKemal/xaubot-ai@10301c8665443d2b83569840df65de49b6890cbe`.
- Baseline XAUBot 12 indicator features; SMC adds four causal BOS/range features from previous 12 completed M5 candles; HMM adds two posterior state probabilities from a two-state Gaussian HMM trained only on past training fold, with **forward filtering only**, never full-series smoothing. Same XGBoost hyperparameters; no optimization against late folds.
- Dataset gaps: no fabricated candles and no five-bar target label crosses a gap. Three expanding chronological folds independently WITHIN each month; 5-bar purge, no overlap of training labels with test dates.
- All numbers are direction-classification accuracy of **five later M5 bars**, NOT executed trading win-rate, return, annual Sharpe, profit factor, or daily +1% expectation.

### Single 70/30 chronological split by month

| Month | XGBoost | Naive training-majority | XGBoost minus majority |
|---|---:|---:|---:|
| Feb 2025 | 50.3654% | 50.1661% | +0.1993 pp |
| Mar 2025 | 52.7157% | **55.9744%** | −3.2588 pp |
| Apr 2025 | 47.9769% | **48.8760%** | −0.8992 pp |

### Independent three-fold-per-month aggregation

Exact sanitized artifacts were independently fetched from the three completed runs and audited by https://github.com/ayabenz/mt5/actions/runs/51728944842 — **SUCCESS**, no historic ticks re-downloaded for this aggregation. Script `research/xaubot_ai/compare_monthly.py` asserts identical source/model versions, sample counts, test folds, no order submissions, no past/future mixing across gaps, and that PF/net P/L are **not claimed**.

| Model | Sample-weighted classification accuracy (9 folds, 9,305 overlapping-horizon test labels) | Folds beating majority |
|---|---:|---:|
| Training-majority baseline | **53.1435%** | baseline |
| Original XAUBot XGBoost | 52.0258% | — |
| XAUBot + causal SMC | 52.0795% | **2/9** |
| XAUBot + past-only HMM | 52.1977% | **3/9** |

**Interpretation:** Neither HMM nor SMC consistently beats even a simple majority-class prediction; all learned models were worse than this naive baseline in aggregate. These 9 folds are **independent month-reset experiments, NOT a single contiguous February–April training/walk-forward account simulation**, and their five-bar horizons overlap. Do not interpret 9,305 labels as 9,305 independent trades, or claim formal statistical significance from naive independent-binomial tests.

## Decision

**Reject promoting either HMM/SMC to XAUUSD automated entry.** No evidence of robust positive net trading expectancy, and classification improvements are sporadic. Keep original EA and `main` unmodified by this research iteration. Do not increase trade risk to overcome weak model edge. Project baseline risk ≤1% equity per order, 3% daily drawdown lock, ≤10% total drawdown, RR 1:2 and 18,000 IDR/USD fixed risk-bound assumption.

## Changes made

- `.github/workflows/xaubot-histdata-mar2025.yml` and `.github/workflows/xaubot-histdata-apr2025.yml` run actual source months independently using pinned SHA256, no broker orders.
- `research/xaubot_ai/compare_monthly.py` compares sanitized fold reports, validates parity and no trading claims.
- `.github/workflows/xaubot-training-month-comparison.yml` reads existing prior run artifacts via `gh run download`, avoiding re-importing ticks merely for comparison.
- Initial aggregator CI failed due wrong Python codec alias `utf8-sig`; corrected to `utf-8-sig` and rerun **SUCCESS**, without changing source data or model.

## Correct next step

A **single contiguous training-only M5 dataset** and cross-month evaluation, e.g. freeze models on Feb training then evaluate next-month March without retraining/test contamination; train on Feb+March then evaluate April (with expanding train prefix only). This should be evaluated before any HMM optimization and then, if strong predictive edge actually appears, implement a bid/ask tick execution simulator with spread 0.50, actual commission, slippage, news and IDR risk. To limit repeated large downloads, prepare a reusable **derived closed-bar cache** verified against original tick archives and cataloged by month and source SHA256, not public raw tick artifacts. This report is NOT that contiguous walk-forward test.

No new input files need be uploaded to complete this round; Google Drive and current GitHub data were sufficient.
