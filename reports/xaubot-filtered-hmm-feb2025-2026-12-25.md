# XAUBot AI HMM causal regime ablation — February 2025

Date: 2026-12-25, branch `ea-ci`. XAUBot upstream pinned to `10301c8665443d2b83569840df65de49b6890cbe`. **No live or demo orders.**

## Data and verification
- Actual SHA256-verified original HistData XAUUSD February 2025 archive, **5,815,784 ticks**, **5,489 closed M5 bid bars**, 20 contiguous bar segments / 19 gaps, no gap imputation.
- GitHub Actions https://github.com/ayabenz/mt5/actions/runs/51723070609 **SUCCESS** (MQL5 trading EA unaffected).
- Unit smoke https://github.com/ayabenz/mt5/actions/runs/51723009018 **SUCCESS**, including filtering prefix invariance, resetting the regime on market gaps, rejecting invalid covariance and absence of trading code.
- HMM uses two **unlabeled** latent states from M5 log-return and relative candle high-low range, with `hmmlearn` GaussianHMM; both the HMM and StandardScaler are **retrained exclusively on a training prefix** of each chronological fold. Five completed M5 bars are purged before the next test window.
- Probabilities are computed using an independent **forward-only recursion** `P(state_t | observations_<=t)`. Never `hmmlearn.predict_proba`/forward-backward smoothing, which could incorporate future candles. Forward state resets on missing M5 observations or session gaps.
- Same fully-observed samples, 12 identical XAUBot engineered features, unchanged shallow XGBoost and 5-bar-ahead price direction target for baseline and HMM-plus-two-posterior-features comparison.
- Training-only month; no May 2025–Jan 2026 validation nor Feb–Nov 2026 untouched holdout.

## Results: classification accuracy

| Training fold | Test labels | Train-majority baseline | XAUBot XGBoost | XAUBot XGBoost + filtered HMM | Delta HMM |
|---|---:|---:|---:|---:|---:|
| 40–60% | 982 | **56.4155%** | 54.5825% | 54.5825% | 0.0000 pp |
| 60–80% | 1,004 | **53.4861%** | 53.3865% | 53.3865% | 0.0000 pp |
| 80–100% | 1,003 | 47.6570% | 47.5573% | **47.8564%** | +0.2991 pp |

Brier:
- Fold 1 baseline/HMM both 0.246179.
- Fold 2 baseline 0.250004 vs HMM 0.250005 (slightly worse).
- Fold 3 baseline 0.254991 vs HMM 0.255040 (worse).

Observed 2-state HMM training emissions: 2,182 / 3,275 / 4,370, with 8 / 13 / 16 independent training chains respectively. Each HMM was fitted without test examples. No labels crossed market gaps.

## Decision
**Reject promoting HMM to an EA entry gate.** HMM improved only the third fold by 0.2991 percentage points; did not beat the training-majority classifier in two of three folds; probability calibration was not consistently better. No statistical positive trading edge established. Classification accuracy is not trading win rate. No backtested PF, net IDR, commission, slippage, historical news, or daily returns were measured. Target +1% net daily is **not achieved**. Risk controls and baseline MQL5 trading EA stay unchanged (risk<=1%, daily DD 3%, overall DD 10%, RR=1:2, fixed 18,000 IDR/USD risk benchmark).

## Changes
- `research/xaubot_ai/hmm_walk_forward.py` new isolated HMM train-prefix/causal-filter comparison.
- `research/xaubot_ai/test_hmm_walk_forward.py` filters prefix invariance, session reset, NaN reset, no order API.
- `research/xaubot_ai/requirements.txt` research dependency `hmmlearn`.
- `.github/workflows/xaubot-histdata-feb2025.yml` HMM experiment on same verified data; uploads sanitized metrics only, deletes source data before artifact publication.
- `research/xaubot_ai/README.md` explains training-only filtering and limitations.

**Next robust gate:** freeze feature/model specification, then test on other training months (e.g. March and April 2025), eventually single contiguous Jan–Apr training and rolling out-of-sample folds. Prefer a data-sourced, market-hours-aware multi-month CSV with SHA256 provenance before interpreting a 'best' indicator. Original `main` branch and EA not touched.
