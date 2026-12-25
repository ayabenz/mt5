# XAUBot AI on real verified HistData — February 2025 (initial research)

Date 2026-12-25. Branch `ea-ci`; original MQL5 EA and `main` unmodified. No broker/order access used by model.

## Data provenance

Original Google Drive `HistData/XAUUSD/ticks/2025/202502` zip SHA256 `324884445f32fb0fa744d907416183c02b2f879cc4119722e5d9727cd01714b1`, size 40,802,436 bytes, matching independent Drive manifest. Normalization based on HistData's fixed EST UTC-5 to UTC+0 via repository `scripts/prepare-histdata-mt5-utc.py`; full 5,815,784 rows checked and normalized. Zip provider month: Feb 2025, used **training partition** only.

SHA256-checked `ticks_to_m5.py` converted normalized bid tick data to 5,489 fully closed M5 bars, omitting unconfirmed terminal bucket, preserving breaks in trading hours. First open UTC `2025-02-02T23:00:00+00:00`; last confirmed close UTC `2025-02-28T21:55:00+00:00`. Source had 19 observed interbar gaps, 1,986 missing M5 calendar slots including closures. Missing bars were **not imputed or treated as zero returns**.

## ML research configuration

Upstream pinned `GifariKemal/xaubot-ai@10301c8665443d2b83569840df65de49b6890cbe`, using only an explicit whitelist of 12 existing feature columns through upstream `FeatureEngineer`. Local XGBoost shallow 35 trees, max depth 2, learning rate 0.05, chronological 70/30 split within Feb 2025 and 5-bar purge; forward target is price direction 5 completed M5 bars later. Cross-gap target labels excluded. Causal prefix re-computation checks actively stopped a leaked segment-length feature gate; regression fix passes.

First successful workflow: https://github.com/ayabenz/mt5/actions/runs/51718447651

Independent re-run with a **training-majority baseline**, https://github.com/ayabenz/mt5/actions/runs/51718991082, all jobs SUCCESS:
- ML XGBoost accuracy **50.3654%** of 1,505 test observations.
- Naive always-predict-training-majority accuracy **50.1661%** on identical observations.
- Absolute improvement **+0.1993 percentage points**, not statistically established as an actionable signal. Overlapping 5-bar horizons introduce dependence between test labels.
- Training positive-class share **54.4135%**, test positive-class share **50.1661%**; that distribution shift is evidence against trusting a single month's training estimate.
- Probability Brier score **0.252727** (an imperfect forecast; lower is better), without independently validated financial significance.


| Metric | Actual |
|---|---:|
| Original HistData quotes normalized | 5,815,784 |
| Fully closed bid M5 bars | 5,489 |
| Market continuity segments | 20 |
| Observed gaps | 19 |
| Training labeled rows | 3,444 |
| Chronological test rows | 1,505 |
| Five-bar target labels crossing closures | **0** |
| Classifier direction accuracy | **50.3654%** |
| Order submissions | **0** |
| Profit Factor, IDR net profit | **Not measured** |

**Interpretation:** No convincing evidence of predictive trading edge. Classification accuracy is not win rate, net profit or the published XAUBot 2.64 PF. The training-majority baseline was evaluated and ML outperformed it by only 0.1993 percentage points, not a demonstrated trading edge. Full execution and spread/slippage/news simulation are absent. All dates and tests remain within project training window; no validation or untouched holdout accessed.

## Infrastructure fixes

1. GitHub's SHA256 repo git checkout failed with SHA1 git client; use read-only REST tarball checkout instead.
2. Install sklearn for XGBoost sklearn API.
3. Source normalizer exports UTC `YYYY.MM.DD HH:MM:SS.mmm`; tick converter now parses that explicitly, retains numeric-millisecond compatibility and checks monotonic timestamps.
4. Avoid use of final unconfirmed 5m bucket.
5. Fix **genuine future-segment-length feature leakage** found by causal recomputation on real data: every partial market segment must compute indicator values, using nulls for unfinished rolling lookback, not filter on eventual segment length.
6. Check zero orders, original SHA, tick count, calendar gaps, and training-only dates in CI. Secrets are scoped to rclone download step; raw dataset removed, only sanitized summary artifact published.

## Decision and next research gate

Candidate remains **signal-only, not trading approved**. Maintain trading limits of ≤1% risk/order, ≤3% daily DD, ≤10% max DD in any future execution simulator. No claim about +1% net equity/day; requires future verified spread-cost/slippage-based tick simulation and out-of-sample. Next steps: majority-class benchmark, multi-month contiguous training / walk-forward, robust M1/M5 signal features, independent MT5 matching P/L simulator with historical USD news filter. Do not train on validation/holdout.
