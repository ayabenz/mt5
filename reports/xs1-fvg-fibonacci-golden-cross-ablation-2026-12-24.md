# XAUUSD Strategy 1 — FVG, Fibonacci, Golden Cross ablation and FVG robustness

Date: 2026-12-24. Branch `ea-ci`. No code change to baseline EA, no merge to `main`, no real/demo orders.

## Experimental implementation

Source `src/XAUUSD_HistData_Scalper_PatternLab.mq5` is an isolated copy of the IDR18000 risk-bound baseline and adds only optional, **closed-bar** entry filters. Baseline parity (all disabled) is explicitly checked against the previously verified March 2025 full-snapshot benchmark.

- **FVG:** bullish three-candle zone uses old candle high (shift k+2) vs recent candle low (shift k), bearish inverse; `k=3..18`, minimum gap `0.10 × M5 ATR`. Current last fully closed M5 candle (shift=1) must touch an uninvalidated gap.
- **Fibonacci:** rolling highest high/lowest low of 50 fully closed M15 candles (no hindsight swing pivots). Last closed M15 candle depth must be within 0.382–0.618. This is a defined operational proxy, **not** discretionary multi-swing Fibonacci.
- **Golden Cross:** EMA20 crosses EMA50 in the latest 12 *closed* M15 candles, bearish reverse. No use of current unfinished bar.
- **Combined:** all three additional conditions apply to the original signal. No grid, martingale, averaging or change to DD protection.

Experiment input sets are `configs/histdata_patterns_baseline.set`, `histdata_patterns_fvg.set`, `histdata_patterns_fibonacci.set`, `histdata_patterns_cross.set`, and `histdata_patterns_combined.set`. Risk is 1% equity/order, daily DD 3%, total DD 10%, spread price max 0.50, SL 1.5×ATR, RR 1:2, assumed fixed USDIDR=18000 as conservative *risk bound*, and technical-only news exemption. No forced MT5 settlement FX conversion.

## March 2025 matrix (training; independent Windows MT5 runs)

Evidence: https://github.com/ayabenz/mt5/actions/runs/51583768762 — five independent jobs **SUCCESS** including MetaEditor 0-error compile and baseline parity.

| Variant | Trades | Net profit IDR | PF | Max equity DD |
|---|---:|---:|---:|---:|
| Unfiltered baseline | 30 | -337,738.21 | 0.52 | 7.13% |
| FVG | 8 | +26,018.07 | 1.17 | 3.20% |
| Fibonacci | 1 | -37,282.68 | 0.00 | 0.62% |
| Golden Cross | 5 | -128,739.19 | 0.00 | 2.82% |
| All three | 0 | 0 | Not meaningful | 0.00% |

**No conclusion of profit robustness from 8 winning-and-losing trades / one positive month.** Profit Factor 1.17 falls below 1.5 target even in that month.

## Frozen FVG across separate training segments

Evidence: https://github.com/ayabenz/mt5/actions/runs/51584429888 — four independent jobs and comparator **SUCCESS**. Source-data parity verified for each baseline/FVG pair.

| Period | Baseline trades | Baseline P/L IDR | Baseline PF | Baseline DD | FVG trades | FVG P/L IDR | FVG PF | FVG DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| February 2025 | 27 | -103,626.30 | 0.84 | 6.26% | 9 | **-119,636.90** | 0.58 | 3.40% |
| Contiguous Q4 2024 | 70 | -595,447.33 | 0.57 | 9.96% | 46 | **-590,033.55** | 0.48 | **10.04%** |

FVG improved Q4 nominal P/L only IDR 5,413.78, while PF deteriorated and equity DD **exceeded the target of 10%** despite the EA's protective locking (equity protections reduce further trading but cannot guarantee a hard maximum due fills/gaps/fees). February FVG P/L and PF were worse than baseline.

## Verdict / fail-closed research policy

- **Reject promotion of FVG, Fibonacci, Golden Cross and combined** based on current training evidence. No indicator add-on is demonstrated to be a stable improvement.
- Do not search thresholds using validation May 2025–Jan 2026 or untouched holdout Feb–Nov 2026. No backtests on those partitions were used here.
- The aspirational **+1% net daily** goal is not achieved; evaluate every trading day including loss and no-trade days. No profits are guaranteed.
- Minimum 300 trades is recommended for statistical review; experiments here are below that threshold. Consider evaluating *market regime* and direction-specific loss causes using known at-entry, completed-candle features rather than adding filters indefinitely.
- Strategy baseline remains preserved as `src/XAUUSD_HistData_Scalper_IDR18000.mq5`. All new files confined to `ea-ci`.
- News filter was explicitly bypassed for technical-only tests, and historic HFM live spread/slippage/comms remain unverified.

## Next actionable research test

First test **separate BUY/SELL attribution and per-session net returns** on a long contiguous *training* segment with the existing EA and verified HistData full-vs-shard parity. Predeclare candidate before running more filters. Target robust risk-adjusted performance and 10% max DD rather than in-sample headline profit. Any modification to protective exit or order sizing requires separate risk regression.
