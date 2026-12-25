# MT5 XAUUSD HistData workflow optimization — December 24, 2026

## Production branch decision

- Development branch: `ea-ci`; no changes merged to `main`.
- Default March 2025 IDR18,000 technical-only backtest: `.github/workflows/histdata-idr18000-march2025.yml`.
- Same EA: `src/XAUUSD_HistData_Scalper_IDR18000.mq5`, `configs/histdata_idr18000.set` unchanged.
- No optimization using validation May 2025–January 2026 or untouched holdout February–November 2026.

## Changes

1. `actions/checkout@v6`: shallow fetch, sparse checkout only `src`, `scripts`, `diagnostics`, and `configs`, no credential persistence.
2. `scripts/setup-hfm-terminal.ps1`: reuse cached official HFM signed installer binary and verify Authenticode on cache hit as well as fresh download. **Windows runner still executes installer each cold terminal instance.**
3. `scripts/histdata-cache-manifest.ps1` + `scripts/histdata-native-state.ps1`: load small, authoritative Google Drive state manifest, key immutable GitHub native snapshot cache to its SHA256, verify source hash before extraction. Fall back to Google Drive on cache miss/mismatch.
4. `scripts/histdata-march-shard.ps1`: build and restore a four-file training shard from a verified original snapshot: `history/XAUUSD_HISTDATA/2025.hcc`, `ticks/XAUUSD_HISTDATA/202502.tkc`, `ticks/XAUUSD_HISTDATA/202503.tkc`, `ticks/XAUUSD_HISTDATA/ticks.dat`. **Only for March 2025 with February as MTF indicator warmup**, not a generic month selector. Preserve complete Google Drive snapshot as source of truth.
5. `diagnostics/inventory-histdata-native.ps1`: confirmed 48 monthly TKC files, four yearly HCC files and an index file. Other date windows require independently validated shards and sufficient warmup.
6. Check parity against archived full-snapshot baseline, fail closed on any mismatch in tested ticks/bars/trades/net-profit.

## Benchmark (actual GitHub Actions logs, checkout through cleanup, approximate)

| Run | Profile | Time | Result |
|---|---|---:|---|
| [51558181025](https://github.com/ayabenz/mt5/actions/runs/51558181025) | Previous HFM installer + full Google Drive snapshot | ~103 seconds | SUCCESS |
| [51559621611](https://github.com/ayabenz/mt5/actions/runs/51559621611) | Cache warm-up + full snapshot, cold | ~104 seconds | SUCCESS |
| [51560900051](https://github.com/ayabenz/mt5/actions/runs/51560900051) | Warm four-file shard | ~68 seconds | SUCCESS |
| [51562960407](https://github.com/ayabenz/mt5/actions/runs/51562960407) | **Default** optimized month-shard workflow | ~74 seconds | SUCCESS |

The measured warm-shard improvement is approximately **28–34%** compared with old baseline, depending on runner overhead. Not a guaranteed speedup for other machines/dates.

The four-file monthly shard archive is **48,025,262 bytes compressed**, versus roughly **1.05 GB of uncompressed full native history**; figures are not the same compression basis.

## Unchanged strategy results and validation

Every successful parity run returned: **5,129,028 ticks**, **5,532 M5 bars**, **30 trades** and **-IDR 337,738.21** net profit on March 2025; this is **not** a profitable backtest. Requested MT5 `Model=4` real ticks; original tick provenance and calendar-news accuracy remain unverified. `AllowTesterWithoutNews=true` is explicitly a technical test override.

## Experimental MT5 binary cache — not promoted

A separate credential-free pristine MT5 terminal-copy experiment (`.github/workflows/histdata-idr18000-pristine-fast.yml`) correctly kept a read-only clean cached source and isolated working copy; however, the fresh working terminal did **not** run the startup preflight script. GitHub run [51561841924](https://github.com/ayabenz/mt5/actions/runs/51561841924) failed preflight. That workflow is manual-only and **not** used by the default pathway. Never cache authenticated terminal `config`, profiles, journals or broker credentials.

## Further improvement potential

- Build and validate separate source-hash pinned shards for each requested training month, including previous-month tick warmup and suitable year HCC, with parity checks against full snapshots.
- Measure cache hit rate, time per step and Actions cache eviction. On cache miss, fall back to existing SHA256 verified Drive snapshot.
- Consider prepacked signed reproducible MT5 builds only after terminal startup, broker login and tester parity pass. Do not cache account credentials.
