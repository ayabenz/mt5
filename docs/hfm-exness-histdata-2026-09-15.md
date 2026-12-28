# XAUUSD HFM vs Exness vs HistData — observed-tick comparison, 2026-09-15

**Goal:** compare three historical quote feeds on the same paired minutes, without modifying the MT5 EA or using profits from different backtest models as evidence. Baseline is the immutable HFM Demo4 archive extracted in [workflow 52345607467](https://github.com/ayabenz/mt5/actions/runs/52345607467). Research branch: `feature/dukascopy-mt5-cache`.

## Provenance and clean/unclean source records

| Source | Variant | Original observed ticks September 15 | UTC source minutes | Data-quality caveat |
|---|---|---:|---:|---|
| HFM | Demo4 `XAUUSD` | 289,432 (full HFM server-date) | 1,380 server-time minutes | Source `.tkc` hash unchanged during sampling; online broker history supplementation cannot be independently excluded |
| Exness | `XAUUSD` (not `XAUUSD_Raw_Spread`) | 254,014 | 1,378 | No invalid quotes; 335 duplicate millisecond timestamp rows preserved |
| HistData.com | Generic ASCII tick quotes | 369,544 valid | 1,380 | **1,357 rows (0.3659%) rejected** due to non-monotonic timestamp ordering; sampled distributions exclude these rows |

Only Bid/Ask observed quote prices are used; no fabricated tick values, execution fills, real trading orders or strategy changes. Both Exness and HistData monthly ZIP downloads are checksum-identified in the machine-readable workflow artifacts.

## Time alignment

HFM timestamps were sampled in broker server time. A prior comparison suggested HFM server = UTC+3 on September 15 from 1-minute price-change agreement (not independent broker clock metadata). Exness archive uses UTC; robust Bid price-return comparison selects offset +3. HistData documentation states EST fixed UTC-5, so its parser initially normalizes to UTC accordingly. **Actual observed quote return alignment selects HFM server minus nominal HistData UTC offset = +2 hours** (not +3). This discrepancy is **explicitly flagged, not concealed or asserted as verified DST metadata**. For HistData, the paired-price results therefore rely on an independently inferred relative shift; absolute timestamps are not proven broker-UTC-equivalent.

## Observed quote distribution in matched minutes

USD per troy ounce. Spread = Ask Close minus Bid Close of the observed final tick within each minute, *not execution spread at EA entry*.

| Feed | Paired minute count | Median spread | P90 | P95 | P99 |
|---|---:|---:|---:|---:|---:|
| HFM vs Exness | 1,258 | **0.340** | 0.360 | 0.410 | 0.450 |
| Exness `XAUUSD` | 1,258 | **0.182** | 0.182 | 0.182 | 0.182 |
| HFM vs HistData | 1,320 | **0.340** | 0.360 | 0.410 | 0.450 |
| HistData (valid quotes only) | 1,320 | **~0.607** | ~0.700 | ~0.720 | ~0.810 |

The user-specified threshold is **HFM median 0.34 ± 0.05 = [0.29, 0.39] USD/oz**. Both alternative feeds fail on this single day. Exness is **below** the interval; HistData is **above** the interval. Different matched-minute populations mean the two provider-to-HFM comparisons are not a direct three-way tick-level match in every minute.

### Frequency, price and completeness

- Exness vs HFM: 1,258 paired M1 minutes, 244,238 Exness observed ticks vs 274,904 HFM, ratio **0.88845**. Median absolute Bid close difference **0.156 USD/oz**, Ask difference **0.153 USD/oz**; M1 Bid candle direction agreement **91.02%**.
- HistData vs HFM after selected relative +2-hour offset: approximately 1,320 paired M1 minutes, 366,911 valid HistData ticks vs 282,254 HFM; ratio approximately **1.300**. Median absolute Bid close difference **0.155 USD/oz**, M1 candle direction agreement approximately **92.9%**. HistData's 1,357 rejected rows mean its population is not unconditionally clean.
- Tick frequency is a count of quote updates and may differ because of source feed, sampling, and provider-specific quote policies. It is **not traded volume**.
- The HFM sample covers 15 September in **server time**, and Exness/HistData files are filtered to 15 September on their declared/source timebases. This causes day-boundary and inferred-offset losses; **paired-minute counts** are the legitimate comparison denominator.

## Trading implications and exclusions

Neither Exness `XAUUSD` nor HistData is spread-equivalent to HFM under the user-specified criterion for this day. Do **not** switch data sources, overwrite HFM spreads, or modify `MaxSpreadPrice` on the EA on this evidence alone. Exness publishes other account types (`Raw_Spread`, etc.), but these were **not** the downloaded working variant and could yield different cost/spread structures.

No MT5 strategy backtest or trading P&L comparison was performed in this feed audit. Commission, slippage, latency, broker contract specification, rollover, historical USD high-impact news filter, and a fresh untouched holdout remain unverified. The September 2026 interval is already inspected, not untouched out-of-sample. For meaningful validation, repeat the provider comparisons across preselected high-volatility, low-liquidity, weekday and news periods using the same account type and confirmed timezone.

## Files and reproduction

- `.github/workflows/hfm-exness-histdata-pilot.yml`
- `research/dukascopy/download_vendor_month.py` — bounded monthly ZIPs, explicit unavailable statuses, source SHA256
- `research/dukascopy/compare_vendor_tick_day.py` — audit quote validity/time order and preserve actual valid observations
- `research/dukascopy/report_vendor_comparison.py` — infer relative clock fit, matched M1 spread distributions, quote/volume/coverage comparisons
- Baseline `hfm-vendor-sample-52345607467` preserved and unchanged.
