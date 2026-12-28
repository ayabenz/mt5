# XAUUSD Dukascopy spread audit: 2023–2026

**Verified workflow:** [GitHub Actions #52282241264](https://github.com/ayabenz/mt5/actions/runs/52282241264) — success, branch `feature/dukascopy-mt5-cache`, commit `e974835cc41f4d25b36737ece7d970ec08823622cbcebcc1200157678e1ad224`. The workflow uses the isolated read-only `src/XAUUSD_Scalper_SpreadStudy.mq5` copy, never the main EA, and preserves the fixed EA entry/risk rules.

## Data provenance and definitions

- XAUUSD source: checksum-verified Dukascopy M1 bid/ask OHLC Parquet, 2023–2026, **1,412,195 observed M1 bars**. No raw observed tick series was provided for this experiment.
- Source spread: `ask_close - bid_close` of the same observed M1 candle, USD per troy ounce. Source `ask_open - bid_open` is calculated separately in `summary.json`.
- MT5 simulated quote spread: `SymbolInfoTick().ask - .bid` on the first simulated tick of a new M5 bar **when the already-closed EMA/RSI signal was detected**. MT5 model `Model=1` is 1-minute OHLC-generated ticks, not real ticks.
- 8,010 actual raw EA signal events in M5, exactly matching the previous independent three-level analysis. **8,009/8,010** signal timestamps matched the exact source M1 timestamp. One 2024 signal has no exact M1 source quote, and was **not filled nor time-shifted**.
- Sessions are fixed and **non-overlapping UTC**: Asia 00–07, London 07–13, New York 13–21, Other 21–24. They intentionally do not adjust for exchange daylight-saving changes or intra-session overlaps.
- All percentiles are empirical quantiles of **combined individual observations** (not averages of annual percentiles). Numeric measures rounded to three decimals below; raw precision retained in machine-readable report.

## Observed source spread — all M1 candles

| UTC session | M1 candles | Median | P90 | P95 | P99 |
|---|---:|---:|---:|---:|---:|
| Asia | 431,721 | 0.460 | 0.770 | 0.840 | 1.147 |
| London | 370,032 | 0.427 | 0.680 | 0.784 | 1.000 |
| New York | 488,622 | 0.427 | 0.707 | 0.790 | 1.050 |
| Other | 121,820 | 0.517 | 0.900 | 1.180 | 2.310 |
| **All** | **1,412,195** | **0.440** | **0.750** | **0.830** | **1.200** |

## Simulated MT5 spread — raw signal samples

| UTC session | Raw signals | Median | P90 | P95 | P99 | Native pass 0.30 |
|---|---:|---:|---:|---:|---:|---:|
| Asia | 2,323 | 0.460 | 0.780 | 0.859 | 1.180 | 194 |
| London | 2,166 | 0.420 | 0.660 | 0.760 | 0.990 | 225 |
| New York | 2,794 | 0.430 | 0.700 | 0.790 | 1.001 | 197 |
| Other | 727 | 0.530 | 0.904 | 1.177 | 2.720 | 27 |
| **All** | **8,010** | **0.440** | **0.750** | **0.830** | **1.190** | **643** |

Native pass counts are computed by the MQL5 `spread<=threshold` expression on the unrounded quote. The study records both the strict native decisions and 15-decimal spread; using `float32` or five-decimal strings for threshold comparisons misclassified values lying at the exact 0.30 boundary, and has been explicitly corrected.

## Diagnostic sensitivity: MaxSpreadPrice

The source EA does not explicitly set `MaxSpreadPrice` in `configs/technical.set` (0.30 is the **MQL5 default**). The isolated test runner adds an explicit `MaxSpreadPrice` override and verifies the runtime value and that risk locks start clear. All other settings match the verified USD baseline: USD 1,000 deposit, 1% risk, RR 2, daily DD 3%, total DD 10%, M5, M1 OHLC simulation.

| Max spread | Raw signal pass | Pass share | Executed trades | Sum annual net USD* | Pooled gross-based PF* |
|---|---:|---:|---:|---:|---:|
| 0.30 | 643 | 8.03% | 67 | -176.92 | 0.5447 |
| 0.40 | 3,244 | 40.50% | 210 | -227.69 | 0.7688 |
| 0.50 | 4,597 | 57.39% | 349 | -134.61 | 0.9070 |
| 0.70 | 6,943 | 86.68% | 207 | -349.84 | 0.6449 |

`*` Each year starts a **new USD 1,000 deposit and risk state**; annual P/L sums and pooled PF do NOT constitute a continuous equity curve or combined drawdown. Changing maximum spread affects trading eligibility and thus the sequence of orders and drawdown lock events. Raw signal-pass counts are independent of position/risk gates. The number of executed trades is therefore **not monotone** as the filter is relaxed.

### 2026 example: sensitivity is unstable

| Max spread | 2026 trades | 2026 net USD |
|---|---:|---:|
| 0.30 | 8 | -4.26 |
| 0.40 | 56 | -12.26 |
| 0.50 | 183 | +125.76 |
| 0.70 | 25 | -81.20 |

A single seemingly profitable configuration in already-inspected 2026 does not demonstrate robustness.

## Validity warning

**All annual MT5 simulations reported History Quality = 0%.** The source is M1 OHLC, spread is derived from aggregated bid/ask bars, execution uses synthetic ticks, and a historical high-impact USD news dataset was not supplied. The apparent agreement between M1 close spread and MT5 quote spread (per-year median absolute difference zero) is **expected because the importer itself derived the custom symbol spread from source M1 close Bid/Ask**; it does not independently validate true real-tick quote behavior or broker spread/slippage. There is no untouched 2026 holdout left for choosing among these variants. Treat all returns and scenario comparisons strictly as **diagnostic**, not as evidence of profitability or a suggestion to trade real funds.

## Reproduction

Files:
- `src/XAUUSD_Scalper_SpreadStudy.mq5` (separate, analysis-only copy).
- `research/dukascopy/analyze-spread-sessions.py` (per-year source SHA256, exact M1-to-M5 matching, percentile arrays).
- `research/dukascopy/aggregate-spread-study.py` (combined empirical percentiles, strict native flags and scenario totals).
- `diagnostics/run-dukascopy-spread-sensitivity.ps1` (four scenarios in isolated demo MT5).
- `.github/workflows/dukascopy-spread-audit.yml` (runs four yearly jobs and publishes JSON/CSV/Markdown reports).

Workflow artifact: `spread-audit-2023-2026-52282241264`. It includes `summary.json`, `session-spreads.csv`, `scenario-results.csv`, and `report.md`.
