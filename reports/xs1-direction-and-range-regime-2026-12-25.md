# Strategy 1 — directional attribution and independent range-regime reversal (research only)

Date: 2026-12-25, branch `ea-ci`. `main` and original baseline EA untouched; no real or demo orders. Goal +1% net equity daily is aspirational, NOT guaranteed and not a reason to increase risk.

## Experiment 1: BUY-only / SELL-only

Reproducible six-run training comparison: https://github.com/ayabenz/mt5/actions/runs/51638168554 (6 Windows MetaEditor+MT5 jobs and comparator SUCCESS; exact original baseline P/L and matching tick/bar input).

| Training | Mode | Trades | Net IDR | Profit factor | Max equity DD |
|---|---|---:|---:|---:|---:|
| Feb 2025 | Baseline | 27 | -103,626.30 | 0.84 | 6.26% |
| Feb 2025 | BUY-only | 22 | -74,880.59 | 0.85 | 5.43% |
| Feb 2025 | SELL-only | 5 | -28,745.71 | 0.77 | 2.83% |
| Q4 2024 | Baseline | 70 | -595,447.33 | 0.57 | 9.96% |
| Q4 2024 | BUY-only | 85 | -556,868.08 | 0.67 | **10.01%** |
| Q4 2024 | SELL-only | 56 | -595,026.98 | 0.57 | 9.95% |

The larger number of Q4 BUY-only trades is due to path-dependent position availability and equity locks; don't mechanically remove losing SELL deals from the baseline to estimate counterfactual profit. Neither direction-only configuration is profitable. BUY-only breaches target max DD. **REJECT PROMOTION.**

Implementation: `src/XAUUSD_HistData_Scalper_DirectionStudy.mq5`, `configs/histdata_direction_{both,buy,sell}.set`, `diagnostics/run-xs1-direction-study.ps1`, `.github/workflows/xs1-direction-study-training.yml`.

## Experiment 2: distinct M5 mean reversion in low-trend M15 regime

Original EMA pullback was not used for entry, to avoid recycling the same weak trigger. Isolated `src/XAUUSD_HistData_Scalper_MRRange.mq5`:

- Bollinger Bands (20, 2.0 standard deviation) on closed M5: candle shift 2 must close outside a band; candle shift 1 must close back inside with reversal direction.
- M15 ADX14 **below 20** on shift 1 to require weak trend; RSI M5 35-55 for BUY and 45-65 for SELL.
- Only fully completed candles and no future swing points; all original protective SL 1.5×M5 ATR, RR=1:2, BE/trailing, 1% equity risk, daily DD 3%, maximum DD 10%, spread max 0.50, fixed USDIDR 18,000 *risk bound*, one position/symbol are unchanged.
- Technical-only tester: historical USD news filter exempted explicitly, not independently validated.

Independent MT5 tester evidence for first run: https://github.com/ayabenz/mt5/actions/runs/51638973200 . Four MT5 jobs SUCCESS; comparator failed due to the artifact download loop requesting `breakout` instead of `mr`. **This was workflow artifact naming, not a failed trading test.** Corrected verification run https://github.com/ayabenz/mt5/actions/runs/51639635399 **SUCCESS**: four independent Windows MT5 jobs and market-input comparator passed.

| Training | Mode | Trades | Net IDR | PF | Max equity DD |
|---|---|---:|---:|---:|---:|
| Feb 2025 | EMA pullback baseline | 27 | -103,626.30 | 0.84 | 6.26% |
| Feb 2025 | Range mean reversion | **7** | **-256,070.79** | **0.00** | 4.56% |
| Q4 2024 | EMA pullback baseline | 70 | -595,447.33 | 0.57 | 9.96% |
| Q4 2024 | Range mean reversion | **36** | **-61,125.37** | **0.91** | **3.40%** |

Additional **frozen March 2025** confirmation (https://github.com/ayabenz/mt5/actions/runs/51640314647 — 2 Windows MetaEditor+MT5 jobs and comparator SUCCESS): baseline 30 trades / **-IDR 337,738.21** / PF 0.52 / equity DD 7.13%; mean-reversion 6 trades / **+IDR 71,417.22** / PF 1.70 / equity DD 2.11%. The +71k positive March result is based on only 6 trades and is NOT evidence for daily +1% gains or a validated edge.

The Q4 range hypothesis **reduced losses and drawdown** substantially but did not generate net profit, and in February it performed much worse than baseline. It is not a robust profit edge, so **do not promote or tune threshold values to rescue a given month**. The total of 49 trades across Q4, February and March individual experiments is still far below 300 and the tests are separate equity resets, not a single contiguous run.

## Contiguous Feb-Apr 2025: decisive path-dependent training check

GitHub Actions https://github.com/ayabenz/mt5/actions/runs/51640829045 — two Windows MetaEditor/MT5 jobs and market-input comparator **SUCCESS** using an uninterrupted account/equity simulation (not sum of reset months). Processed **17,123,261 ticks**, **16,804 tester M5 bars** in both models.

| Range | Variant | Trades | Net IDR | Profit Factor | Max equity drawdown |
|---|---|---:|---:|---:|---:|
| Contiguous Feb-Apr 2025 | Original EMA pullback | 59 | -498,428.15 | 0.64 | 9.98% |
| Contiguous Feb-Apr 2025 | Fixed M5 range MR | **14** | **-323,607.28** | **0.28** | **6.26%** |

While the MR model **reduced drawdown** versus the baseline, the contiguous PF **worsened significantly**, and losses persisted. This confirms the March 6-trade profit **was not a reliable performance improvement** when tested as one continuous account path. Both models fail +1% net daily target and PF>=1.5 research criterion. **Do not promote MR model**.

## Decision and next evidence gate

Both alternatives failed to establish reliable positive expectancy. Historical calendar news, true broker fill/slippage/commission and account-conversion uncertainty also remain. Do not merge to `main`, force daily trades, increase 1% risk, or claim +1% net every day.

Next stage is a **day-by-day equity and signal-regime audit** on a LONG contiguous training period: report zero-trade days; realized and mark-to-market net daily returns; session/market-regime attribution; fixed costs and drawdown. Choose new entry design from a predeclared hypothesis and test on multiple independent training segments before freezing a candidate for validation May2025–Jan2026 and untouched holdout Feb–Nov2026.
