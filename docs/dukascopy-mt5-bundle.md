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
