# Dukascopy M1 V3 entry-minute execution audit — 2026-12-25

## Reproducible evidence

- [Successful GitHub Actions run 51766245453](https://github.com/ayabenz/mt5/actions/runs/51766245453); V3 artifact `dukascopy-v3-entry-minute-four-arm-audit` (artifact ID 17840782470).
- **14/14** regression tests passed: 4 original V2 invariants, 3 past-only feature tests and 7 new V3 entry-minute/quote-side/gap/lot risk tests. Verified 2023/2024/2025 Drive source Parquet SHA-256 against its manifest; no Dukascopy re-download.
- TRAINING ONLY: **2023-01-01 through 2025-04-30 UTC**. Validation 2025-05 through 2026-01 and untouched holdout 2026-02 through 2026-11 were **not used**.
- V3 adjustment versus V2: entry at M1 open after completed M5 signal checks that same M1 candle's Bid/Ask SL/TP; when OHLC cannot determine which threshold was first hit, assume **SL first**. Gap-through stops fill at adverse opening quote, no same-bar reentry, and equity gates track adverse 1-minute extremes (still a proxy, not tick-level execution).
- Costs are **hypothetical**, not broker-certified: USD 3.50/lot/side commission and USD 0.05/oz slippage, fixed conversion 18,000 IDR/USD.

## Frozen four-arm results (starting IDR 6,000,000)

| Arm | Closed P/L IDR | Profit Factor | Closed Trades | Estimated maximum drawdown |
|---|---:|---:|---:|---:|
| V3 Baseline | -620,025.06 | 0.6036 | 53 | 10.3338% |
| Relative Volume ≥1.2× | -454,982.03 | 0.7301 | 62 | 10.5380% |
| Candle body strength ≥50% | -583,808.64 | 0.5361 | 41 | 10.2056% |
| Both filters | -570,057.86 | 0.3275 | 26 | 10.3433% |

For direct comparison, the previous V2 baseline on the same cost scenario reported **-616,769.14 IDR**, PF **0.6048**, 53 trades, max DD estimate **10.2795%**; V3 slightly worsened the baseline closed P/L by **3,255.92 IDR** and changed DD accounting. Do **not** interpret close results as proof that intra-minute dynamics have been reproduced.

### Root cause and result interpretation

The V2 backtester did not check stop/take during the M1 candle where an entry was placed. V3 checks that candle and uses the conservative stop-first rule. V3 and V2 intentionally coexist so parity differences are auditable. A subset of outcomes changes; the exact event-by-event reasons are in the artifact trade ledgers. The relative-volume arm still has negative expectancy, PF below 1, and DD above 10%; it is not approved for deployment. Neither training improvement nor a successful workflow proves profitable live trading.

### Remaining explicit technical limitations

- Full tick ordering is unknown: M1 candle High and Low do not indicate whether SL or TP occurred first.
- The historical USD high-impact news filter was **not applied**; running `--technical-only-no-news` is an explicit research exception.
- Dynamic BE/trailing, true broker OrderCalcProfit/min-lot/contract mapping, margin/stop levels, swaps, price-dependent conversion and latency remain unverified; stop-equity excursions can overshoot 10%.
- A fixed contract of 100 oz/lot and fixed IDR conversion were retained as previous project assumptions, not proven broker-equivalent.
- V3 tests prove selected invariants, not full parity with MetaTrader 5.
- No parameter optimization was performed; the four arms remained frozen.

## Decision and next step

**No promotion.** Keep risk bounded at 1% per trade, 3% daily, 10% total; do not loosen limits to hide drawdown. Next: obtain executable bid/ask tick data on a representative *training-only* subset and compare fill timing, same-minute stop/take ordering and spread-adjusted net P/L; obtain independently audited USD historical news and broker contract terms before validation. Do not optimize on untouched holdout.
