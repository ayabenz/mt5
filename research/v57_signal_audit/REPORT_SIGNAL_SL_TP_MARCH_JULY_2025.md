# V5.7 — first-passage SL, TP1, TP2 signal outcomes on Exness real ticks

Date: 2026-12-29. Research branch: `research/v57-signal-audit`. **No trading or trading P&L calculation.**

## Reproducible successful evidence
- March 2025: https://github.com/ayabenz/mt5/actions/runs/52456662521 — SUCCESS, 4,108,358 BID/ASK ticks.
- July 2025: https://github.com/ayabenz/mt5/actions/runs/52456668896 — SUCCESS, 3,971,078 BID/ASK ticks.
- Total **8,079,436** historical Exness quotes analyzed and **281 V5.7 activations** (MAIN, COUNTER, ALT). EARLY warnings intentionally excluded because they carry no own SL/TP levels.
- The P0 indicator was NOT modified. Numerically verified independent P2 as-of replay provides 8-decimal SL, TP1, TP2 levels matched bijectively to P0 setup activation timestamp, signal kind and direction, within 0.005 USD/oz tolerance. Raw BID and ASK exported at 8 decimal places.
- Python implementation: `research/v57_signal_audit/analyze_signal_first_passage.py`.
- The tester was requested with `Model=4` (real ticks) using custom symbol `XAUUSD_EXNESS` restored from SHA256-audited native history; no MT5 orders opened.

## Definition of each outcome
We evaluate **each signal independently**, from the first Exness tick strictly later than the activation timestamp. BUY compares SL/TP to the **BID**; SELL compares to the **ASK**, not candle OHLC. A setup does *not* need to be filled at its original entry zone — this is an analysis of the indicator's **directional signal and displayed SL/TP levels**.

- **TP2_REACHED**: TP1 and then TP2 reached before SL. With a gap, TP1 and TP2 can first be observed at the same tick.
- **TP1_THEN_SL**: TP1 reached but price later touches SL before TP2.
- **SL_BEFORE_TP1**: SL touched without previously reaching TP1.
- **CENSORED_END_OF_DATA**: neither SL nor TP2 reached before the historical test window ended.
- Other indicators of interest: time to TP1 / time to terminal outcome, and event statuses after 1h/4h/24h. Stop and TP2 are terminal for this *signal-following* analysis; TP1 is an intermediate milestone, not a trade fill.

## Results

| Outcome | March 2025, N=141 | July 2025, N=140 | Combined N=281 |
|---|---:|---:|---:|
| TP2 before SL | 82 | 94 | **176** |
| TP1 then SL, before TP2 | 19 | 22 | **41** |
| SL before TP1 | 38 | 24 | **62** |
| Still unresolved at data end | 2 | 0 | **2** |
| TP1 ever reached | **101 (71.6%)** | **116 (82.9%)** | **217 (77.2%)** |
| TP2 ever reached before SL | **82 (58.2%)** | **94 (67.1%)** | **176 (62.6%)** |

By signal kind:

| Kind | N | TP2 before SL | TP1 then SL | SL before TP1 | Unresolved |
|---|---:|---:|---:|---:|---:|
| MAIN | 242 | 161 | 36 | 44 | 1 |
| COUNTER | 26 | 10 | 4 | 12 | 0 |
| ALT | 13 | 5 | 1 | 6 | 1 |

All results derive from the pinned successful job's `signal-outcomes.json`; the per-setup `signal-outcomes.csv` is included in both run artifacts.

## Within fixed horizons (any kind)
- March **within 1 hour**: TP2 54, TP1 reached without terminal SL/TP2 35, TP1 then SL 3, SL before TP1 26, no touch 22, censored 1.
- July **within 1 hour**: TP2 54, TP1 only 44, TP1 then SL 6, SL before TP1 15, no touch 21.
- Full outcome may need more time than 1 hour; these horizon categories are not interchangeable with final categorical outcomes.

## Critical interpretation and limitations
1. **Directional touch-rate is not an executable trade win rate.** An actionable fill could be absent if price never returns to the entry zone, spread changes, minimum lot/risk rules block an order or an order is rejected. Prior March execution-estimate simulations were negative even though more signal TP targets are observed.
2. Individual setups can overlap in market time; each is counted independently for outcome quality. No position limit is applied to these signal observations.
3. News, session filters, fees, stops/spread execution restrictions and slippage are intentionally *not applied* in this specific signal-level diagnostic. BUY BID / SELL ASK accounts for historical quote-side differences, but does not establish order-fill parity.
4. The two unresolved March signals remain censored rather than labeled wins or losses. Prices beyond the captured month were not searched for this report.
5. No Feb–Nov 2026 untouched holdout was queried.
6. These samples support further study of MAIN signals, but are not evidence of standalone profitability or broker-native execution.

## Technical next analysis
A separate entry-mode comparison should condition outcome observation on **actual achievable entry** (market at the post-signal quote versus pullback zone) using identical tick windows, plus realistic broker account commission/news/session filters. Maintain the user-facing indicator V5.7 unchanged.
