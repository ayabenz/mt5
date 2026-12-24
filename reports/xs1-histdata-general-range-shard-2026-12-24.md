# XAUUSD Strategy 1 — parameterized HistData training backtest

## Implemented on `ea-ci` (2026-12-24)

Workflow: `.github/workflows/xs1-histdata-range-backtest.yml`

Select **Run workflow** on GitHub Actions and enter:
- `from_date`: `YYYY.MM.DD`, example `2025.03.01`
- `to_date`: `YYYY.MM.DD`, example `2025.03.31`

Supported by this automated training-only workflow: `2023.02.01` through `2025.04.30`, up to 12 months per run. January 2023 currently blocked because the December 2022 warmup tick file is not present. The untouched validation and holdout partitions are intentionally excluded.

### Native file selection

`scripts/histdata-range-shard.ps1` selects `ticks/XAUUSD_HISTDATA/YYYYMM.tkc` for every selected month, **plus one immediately prior month for warmup**. It includes annual `history/XAUUSD_HISTDATA/YYYY.hcc` for every relevant year, and `ticks/XAUUSD_HISTDATA/ticks.dat`.

On a cold cache miss, restore the original immutable, SHA256-verified full native snapshot from Google Drive or the SHA256-keyed GitHub cache. Build a date-range ZIP with only the required MT5 files; keep its source SHA256 and own SHA256 in a manifest. On a warm hit, read and validate the manifest, ZIP hash and exact ZIP paths, then restore on a clean isolated Windows runner.

A cache key includes the authoritative snapshot SHA256, start/end dates and schema version. It cannot silently reuse another data revision or different requested range.

### Compile / tests / risks

- Same EA, no signal change: `src/XAUUSD_HistData_Scalper_IDR18000.mq5`.
- Spread max `0.50`; risk 1% equity; RR 1:2; max daily DD 3%; max equity DD 10%.
- Fixed USDIDR=18,000 is a conservative risk estimation bound, **not MT5 tester settlement conversion**.
- Real-tick model `Model=4` is requested.
- USD historical economic news remains unvalidated: `AllowTesterWithoutNews=true` is technical-only.
- Downloaded archives and source Google Drive snapshot are not modified; `main` remains untouched.

### Proven parity — March 2025

| Run | Restore | Result |
|---|---|---|
| [51564640810](https://github.com/ayabenz/mt5/actions/runs/51564640810) | Full source → generated range shard | SUCCESS |
| [51565133305](https://github.com/ayabenz/mt5/actions/runs/51565133305) | Cached range shard, four native files | SUCCESS |

Both produced the same tested March 2025 outputs as original full source run [51558181025](https://github.com/ayabenz/mt5/actions/runs/51558181025): 5,129,028 ticks, 5,532 bars, 30 trades, net profit -IDR 337,738.21.

Measured warm range workflow (checkout to job cleanup): approximately 80 seconds. It is not guaranteed for other requested periods.

**Other windows are not certified equivalent to the full snapshot yet**. The workflow reports `full_snapshot_parity_verified=false` for non-March windows; those outputs are diagnostic until compared with a baseline using the full native state for exactly the same date range. One prior month may be insufficient warmup if strategy settings change or MT5 requires additional bars.

No automatic strategy tuning is allowed on validation or untouched holdout.
