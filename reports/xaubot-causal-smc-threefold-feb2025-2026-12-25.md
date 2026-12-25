# XAUBot AI causal SMC ablation — February 2025 (three chronological folds)

Branch `ea-ci`, 2026-12-25. Real HistData original SHA256 `324884445f32fb0fa744d907416183c02b2f879cc4119722e5d9727cd01714b1`; 5,815,784 ticks, 5,489 closed M5 bid bars, 19 intra-month gaps. GitHub Actions run **SUCCESS**: https://github.com/ayabenz/mt5/actions/runs/51721931805 . No credentials in research artifacts; no orders executed.

## Predeclared hypothesis and immutable method

The upstream XAUBot 12 features alone were weak (single Feb last-30%-split accuracy 50.3654% vs majority 50.1661%). Test **causal SMC-inspired breakout of structure (BOS)** features in a fixed ablation:

- Last 12 PRIOR completed M5 highs/lows (exclude signal bar) define resistance/support.
- Features: last candle closes beyond prior high (bullish BOS), below prior low (bearish BOS), position within previous range, and signed candle body as fraction of its own candle range.
- No ZigZag, no future-confirmed swing/pivot, no hindsight trend state. Features reset across missing M5 intervals; no forward filling.
- Identical valid samples for baseline 12-feature model and augmented 16-feature model, same XGBoost 35 trees/depth 2/learning rate 0.05, same train-majority predictor.
- Expanding-window fixed train boundaries at 40%, 60%, 80% of observed February M5 bars; next 20% is the test fold, final fold truncated at month end. Five-bar purge plus no labels crossing market session gaps. The next-five-closed-M5 candle direction is a **classification label**, NOT tradable net P/L.
- All unit tests / no-order contracts and prefix-causality tests **SUCCESS**. No live/demo positions. No untouched validation/holdout.

## Results (test accuracy)

| Fold | Test observations | Train-only majority | XAUBot original 12 features | XAUBot + causal BOS | Change vs original |
|---|---:|---:|---:|---:|---:|
| 40→60% | 982 | 56.4155% | 54.5825% | 55.4990% | +0.9165 pp |
| 60→80% | 1,004 | 53.4861% | 53.3865% | 53.3865% | 0.0000 pp |
| 80→100% | 1,003 | 47.6570% | 47.5573% | 47.5573% | 0.0000 pp |

Brier scores:
- Fold 1: baseline 0.246179 vs SMC 0.245949 (tiny improvement).
- Fold 2: baseline 0.250004 vs SMC 0.250355 (worse).
- Fold 3: baseline 0.254991 vs SMC 0.255009 (worse).

**Result:** SMC additions did not beat the naive training-majority direction benchmark in ANY of the three sequential folds, although they slightly improved the XAUBot model's first fold. No demonstrated robust predictive edge; no P/L, PF, fills, spread, slippage or historical USD news tested. Overlapping five-candle test labels make naive binomial confidence claims inappropriate.

## Changes and testing

- `research/xaubot_ai/walk_forward.py`: strict closed-candle, previous-12-bar structure with gap reset, chronological fixed expanding test splits, shared-sample XGBoost and majority benchmark.
- `research/xaubot_ai/test_walk_forward.py`: structure prefix invariance, gap reset, previous-bars BOS validation and zero-order API tests.
- `.github/workflows/xaubot-histdata-feb2025.yml`: appends SMC comparison after existing verified monthly data import, preserving raw tick removal before artifact publish.
- `research/xaubot_ai/README.md`: explains current capabilities and no-HMM-yet limitation.

CI caught an initial **unit test precondition issue** and then a structure-transform 300-candle training requirement applied too early. Both repaired without altering model hyperparameters or HistData, final smoke https://github.com/ayabenz/mt5/actions/runs/51721717502 **SUCCESS**, final real-data test above **SUCCESS**.

## Decision

**Do not promote SMC model.** Neither the baseline nor augmented model demonstrates sufficient out-of-sample training-period predictive skill to justify execution. User's target +1% net equity per trading day is **not** achieved. No change to original MQL5 EA, risk 1%/trade, max daily DD 3%, total DD 10%, fixed USDIDR 18,000 research bound or `main`.

**Next gate:** Evaluate truly separate contiguous months on a fixed training plan (e.g. Jan–Apr 2025) with immutable hypotheses before HMM. For HMM specifically, train only on *past* observations per fold and derive **filtered** state probabilities in time order; conventional HMM smoothing (posterior over full sequence) leaks future regime information. Then build matching tick-level execution test with spread/fees, news, and native MT5 parity prior to any trading recommendation.
