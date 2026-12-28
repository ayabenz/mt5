# Dukascopy XAUUSD MT5 cached M1 history (2021–2026)

## Provenance and limits

- Source: original Dukascopy **M1 bid/ask OHLC**, archived on Google Drive as yearly Parquet with source SHA-256 manifest.
- Six complete-to-archive annual shards, 2021–2026, total **2,121,174 observed M1 bars**. Year 2026 is limited to the downloaded source end; do not describe it as a complete calendar year.
- **Not real ticks.** MQL5 imports observed bid OHLC as M1, ask-bid close spread, and tick_volume=1 proxy. Do not claim true bid/ask tick sequence, native real-tick tester provenance or authentic tick volume.
- Each validated annual snapshot has `XAUUSD_DUKASCOPY_M1` as the custom symbol when restored individually.
- MT5 importer and checksum validation were proven on Windows GitHub Actions with HFM demo-only terminal.

## Verified native cache and restoration

Workflow: `.github/workflows/dukascopy-mt5-bundle.yml`.
Source of truth: six Drive native ZIPs plus per-year SHA-256 manifests under `XAUUSD/MT5-M1/<year>.native.{zip,json}`.
Fast path: GitHub Actions immutable cache key `dukascopy-mt5-yearbundle-v1-<digest>`, with digest from all six source manifests.

The bundle holds six **independent yearly** MT5 native-history ZIPs. Restore only the desired year into an isolated runner's `MT5_HOME/bases/Custom`, not by merging the ZIP files. Before backtesting, check ZIP SHA-256 against the corresponding manifest, restore that year's Custom directory and use `Dukascopy_M1_Verify.mq5` to check yearly `CopyRates` against its source row count. Use a demo-only configuration with live trading disabled.

Automated bundle test: [run 52232490456](https://github.com/ayabenz/mt5/actions/runs/52232490456) (six annual hashes + MT5 CopyRates verified).
Fresh-runner reuse proof: [run 52232821422](https://github.com/ayabenz/mt5/actions/runs/52232821422) (`DUKA_BUNDLE_GITHUB_CACHE_HIT=true`, six years read back successfully).

## Single-symbol combined import limitation

The experimental `dukascopy-mt5-merged.yml` is manual-only. Importing all 2,121,174 M1 bars to one symbol accepted each annual shard, but after the last import `CopyRates` retrieved only 326,927/354,346 bars for 2021, even when `TERMINAL_MAXBARS=5,000,000`. Splitting across two same-terminal symbols did not remove the observed mismatch. Neither result is acceptable as an independently verified complete six-year single-symbol cache.

Do not publish this experimental cache as verified, silently drop missing bars, or claim it supports a single uninterrupted six-year backtest.

## Trading validation

Use yearly tester runs with consistent broker conditions and unmodified strategy inputs. Aggregate raw transaction metrics across years and keep untouched holdout years separated. M1 OHLC from Dukascopy is not HFM real-tick data; the tester must not claim to use observed real ticks. News-calendar history and spread/slippage limitations remain independent validation requirements.

## Annual MT5 backtests and cross-year aggregation

Workflow: `.github/workflows/dukascopy-mt5-annual-backtest.yml`.
Six Windows jobs use exactly the same `src/XAUUSD_Scalper_V1.mq5` source and `configs/technical.set` inputs (risk 1%, RR 2, daily DD 3%, maximum DD 10%), deposit IDR 1,000,000, leverage 1:1000, M5 entries. Each job downloads one immutable yearly snapshot from the verified six-year GitHub cache, checks the source and archive SHA-256, re-reads the entire annual M1 series through MT5 `CopyRates`, compiles the EA, and starts a single annual Strategy Tester run.

**The correct tester model for this OHLC-only source is `Model=1`, i.e. MT5 1-minute OHLC ticks generated from M1 bars. It is not Every Tick Based on Real Ticks.** Explicit `AllowTesterWithoutNews=true` is technical-only and means USD historical news avoidance has NOT been independently validated. The resulting `History Quality` metric must be preserved and disclosed; a nonzero tester bar count alone is not proof of high-quality execution modeling.

Each job publishes:
- `year-YYYY-cache.json` verified provenance and annual M1 bar count.
- `year-YYYY-metrics.json` allowlisted tester metrics.
- `year-YYYY-status.json` audited inputs, date range, model and tester counts, **only when bars/ticks are nonzero**.
- `year-YYYY-deals.json` allowlisted completed deal fields (no login IDs, ticket IDs or comments). If the tester deals table is not recognized, the extractor declares unavailable rather than inventing records.

The aggregation job runs even if annual jobs fail. `scripts/aggregate-dukascopy-backtests.py` produces `summary.json`, `annual.csv`, `deals.csv` and `report.md`. It must fail if any one of the six year-status files is absent or invalid and must display `N/A` for missing years. It **never** sums Profit Factors, Sharpes, or per-year maximum drawdowns into a fictitious six-year portfolio statistic. Each annual run starts with its own deposit, so even summed annual net P/L is not a continuous capital-curve result.

### Initial execution finding

[Run 52237647865](https://github.com/ayabenz/mt5/actions/runs/52237647865) showed that 2024–2026 did generate annual tester bars and ticks (respectively 70,641 / 353,133; 70,350 / 351,656; 69,515 / 347,539) but each reported zero executed trades and `History Quality=0%`. 2021–2023 generated zero tester bars/ticks **even when the independent nontrading control EA was substituted**, despite passing native `CopyRates` annual history checks. These years are INVALID, not zero-profit years. The full six-year performance claim is withheld pending root cause confirmation. A later diagnostic checked custom-symbol contract start/expiry (0/0) and trade mode 4 for 2021–2022, ruling out an obvious contract date restriction.

The 2026 data has already been inspected; the originally planned untouched holdout is no longer untouched for any further tuning of this baseline. Choose a new future untouched window before optimization or performance claims.

## USD-denominated six-year diagnostic — 28 December 2026

The 2021–2023 tester failure was isolated with **nontrading control-EA** probes: IDR denomination gave zero bars, while USD denomination read normal bars using the same Dukascopy snapshots. This is consistent with missing historical currency-conversion data, not an EA-entry regression. The exact cross rate is not independently proven.

- [Six-year USD run 52273203231](https://github.com/ayabenz/mt5/actions/runs/52273203231): all six jobs succeeded, original EA compiled unchanged, fixed risk 1%, RR 2, daily DD 3%, max DD 10%, deposit **USD 1,000**, leverage 1:1000, 1-minute OHLC model. **Not comparable as the same capital scenario to the prior IDR 1,000,000 tests.**
- [Deterministic reaggregation 52274243372](https://github.com/ayabenz/mt5/actions/runs/52274243372): reuses sanitized annual artifacts without rerunning MT5.

| Year | Trades | Net result (USD) | Report PF | MT5 Equity Drawdown Maximal (%) |
|---|---:|---:|---:|---:|
| 2021 | 24 | -102.63 | 0.36 | 10.26 |
| 2022 | 116 | +99.60 | 1.19 | 13.15 |
| 2023 | 24 | -101.80 | 0.28 | 10.18 |
| 2024 | 27 | -54.98 | 0.67 | 10.12 |
| 2025 | 8 | -15.88 | 0.69 | 5.17 |
| 2026 | 8 | -4.26 | 0.86 | 3.84 |

Sum of independent yearly net results: **-USD 179.95**. Gross P/L-based pooled PF: **0.834**; **207** closed trades, **414** deal rows, with profit+swap+commission totals verified against annual MT5 reports. **Four years exceed the specified 10% MT5 maximal-equity-drawdown percentage.** The years all start with independent deposits and risk states, so no six-year compounded return or combined maximal drawdown is inferred.

**Critical:** MT5 reports `History Quality=0%` in every annual run. Hence these are diagnostic simulations, not performance-grade backtests or verified profitability. The source is Dukascopy M1 OHLC (synthetic tester ticks), not raw real tick data; bid/ask intra-minute execution and historical high-impact news filtering remain unverified. The 2026 holdout has been inspected and is not untouched for subsequent tuning.
