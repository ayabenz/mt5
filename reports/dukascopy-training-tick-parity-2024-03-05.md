# Dukascopy Raw Tick / M1 Bid-Ask Parity — 2024-03-05 UTC (training only)

## Verified run

- GitHub Actions: https://github.com/ayabenz/mt5/actions/runs/51768356376
- Status: **completed success**; 5/5 tick-audit regression tests passed.
- Artifact `dukascopy-one-day-training-tick-parity-audit` (ID 17841841726).
- Tick source: pinned `dukascopy-node@1.52.0`, `-t tick -f csv -v`; window **2024-03-05 UTC inclusive through 2024-03-06 UTC exclusive**.
- Stored M1: verified SHA-256 from the 2024 Google Drive Parquet manifest, reusing existing dataset; **no M1 redownload**.
- This is a **research quality/control audit**, not validation of the full MT5 EA or transaction profitability.

## Tick-vs-M1 results

| Metric | Actual result |
|---|---:|
| Tick rows | 157,030 |
| Source M1 rows in window | 1,380 |
| Tick reconstructed M1 rows | 1,380 |
| Matched minutes | 1,380/1,380 |
| Missing minutes either side | 0 |
| Maximum absolute OHLC price discrepancy (8 Bid/Ask fields) | 0 |
| Median ticks/minute | 82 |
| p95 ticks/minute | 344.15 |
| Maximum ticks/minute | 791 |
| Tick spread median USD/oz | 0.330 |
| Tick spread p95 USD/oz | 0.377 |
| Tick spread maximum USD/oz | 1.424 |

This supports the correctness of stored M1 OHLC reconstruction **for one sampled trading day only**. No guarantee is made about the 2021–2026 data outside this sampled window. Quote volume is Dukascopy feed volume, **not consolidated exchange-traded volume**.

## Illustrative first-touch diagnostic

Using *synthetic* entries at the first tick of each minute, and symmetric $1.00/oz STOP and TAKE barriers for both buy and sell, among 2,760 directional cases over 1,380 minutes:

- Both STOP and TAKE touched in the same minute: **12 cases**.
- First touch STOP: **9 cases**.
- First touch TAKE: **3 cases**.

**Interpretation:** V3's stop-first rule is intentionally pessimistic for a bar that touches both thresholds. It would disagree with actual observed tick ordering in 3 of the 12 synthetic ambiguous cases. These 2,760 probes are not actual strategy signals or orders. Do not transfer the 9:3 ratio to real strategy trades without matching actual entry times, stops, takes, and complete tick paths.

## Boundaries and follow-up

1. The tick series comes from the Dukascopy feed, not actual account-broker fills. Commission, slippage, liquidity, latency and MT5 contract/volume rules remain unverified.
2. The current V3 entry price is the M1 candle's first quote, not guaranteed executable at the next live tick with broker latency.
3. Historical USD news filter remains absent in this research branch, explicitly guarded by `--technical-only-no-news`; do not claim that the production EA's news controls have been verified.
4. Next comparison should match actual V3 trade ledger entry/stop/take to ticks on **selected days within training only**. Do not run or optimize on validation or the untouched 2026 holdout based on this audit.
5. The baseline training V3 remains **unprofitable** (net IDR -620,025.06, PF 0.6036, max equity DD estimate 10.33%); the tick quality audit does not improve those figures.

**Decision:** No model promotion, no trading, no main branch change.
