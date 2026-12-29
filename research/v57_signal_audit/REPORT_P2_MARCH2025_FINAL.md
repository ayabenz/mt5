# V5.7 P2 final March-2025 closed-as-of replay, historical USD news and execution-model scenarios
Date: 2026-12-29

## Verified success
**Windows runner**: https://github.com/ayabenz/mt5/actions/runs/52448714663, conclusion `success`.
**Artifact**: `v57-exness-p2-month-52448714663` including as-of snapshot, signal oracle CSV, full replay CSV, parity JSON, 42-event news audit, modeled execution estimates and MT5 compile logs.
**Research-only branch**: `research/v57-signal-audit`, no changes to `main`, `ea-ci`, or live EA.

- Instrument: imported Exness BID/ASK native custom MT5 symbol `XAUUSD_EXNESS`, **run in an HFM MT5 demo terminal**. This is *not* a native authenticated Exness trade execution report.
- Training sample 2025-03-01 through 2025-03-31; requested Every tick based on real ticks, MT5 `Model=4`.
- Native database 2025-2026 restored and audited; 4,108,358 BID/ASK ticks and 5,539 strictly closed as-of M5 snapshots over March.
- Six timeframe closed M5, M15, M30, H1, H4, D1 indicator snapshots; SOURCE MQL5 `iMA/iRSI/iADX/iATR` and MTF SR zones use only closed as-of candles. No lookahead violations reported.
- Independent `replay_v57_p2_asof.py` compared P0 oracle signal events: **386/386 matched**, **0 missing**, **0 extra**. MAIN 116, COUNTER 16, ALT 9, EARLY 245.
- Independent `verify_v57_p2_price_parity.py` compared each activation's M5 candle origin timestamp, zone_low, zone_high, SL, TP1, TP2: **PASS** with tolerance 0.00501 USD/oz, no differences.
- **Natural `backfilled_m5_snapshots=0`** in March data. Backfill loop implemented and tested using artificial skipped M5 tick callback. A real interrupted market-data/terminal replay parity case still needs independent proof.

## Provenance-verified high impact news
- Historic USD economic calendar exported **outside** MT5 Strategy Tester via `CalendarValueHistory` using MT5 demo terminal: https://github.com/ayabenz/mt5/actions/runs/52447139325.
- 299 returned economic-calendar values; **42 `CALENDAR_IMPORTANCE_HIGH` USD entries**, including concurrent releases sharing timestamp.
- Historical UTC conversion corroborated with 7 official US macro release-time anchors around March 9 DST.
- Source archive SHA256 `6b93e3e26d08f25a729a1cd332a8f15231eff69160d7fd87a50d2268dd95269a`.
- Normalized March UTC/ET archive pinned SHA256 `22f6bd75a65430a83ae4a879d37bc3d7e175b53bb471c88838646179f5d8ba44`. Source and coverage proof recorded in repo: `research/v57_signal_audit/calendar/mt5_usd_high_2025_03.csv` and `..._proof.json`.
- Calendar archive verification run https://github.com/ayabenz/mt5/actions/runs/52447557034 succeeded.
- Entry/activation blackout: **60 min before / 30 min after** each high-impact USD event. **4 original signal candidates** were suppressed at activation according to simulation. Archive scope is all MetaQuotes-classified USD HIGH entries in March, not the universe of every third-party news feed.

## March scenario comparison (USD $10,000 starting notional)
| Model | Est. fills | Est. closed | Open | Estimated closed-only P&L | Max observed modeled equity DD | Win/loss closed |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Prior P1, no news/strict broker rules, 0 commission | 25 | 24 | 1 | **-$358.97** | 7.6661% | 7 / 17 |
| P2, 42 high-impact news & broker metadata checks, $0/lot/side | 23 | 22 | 1 | **-$155.23** | 6.7966% | 7 / 15 |
| P2, same news/broker checks, $3.50/lot/side | 23 | 22 | 1 | **-$199.30** | 6.9216% | 7 / 15 |

- Both P2 scenarios used adverse `0.02 USD/oz` slippage on entry/exit; spread from Exness historical tick BID/ASK. $3.50/lot/side is a **stress scenario**, not an established exact commission tariff for this custom symbol/target account.
- Gross and costs are estimates; 1 open ALT BUY is not marked into reported **realized-only** P&L, so realized equity **is not final marked-to-market equity**.
- P2 no-commission estimated win/loss ratio 7/15, PF computed from 22 net closed simulated trades approx **0.894**; fee-stress scenario PF approx **0.863**. Sample only 22 closes, below project minimum 300 for strong inference.
- The $203.74 difference between P1 baseline closed P&L and P2 filtered no-fee results is **a composite** of event suppression, zone-level normalization, broker constraint enforcement and position-path dependence, **not isolated causal news filter alpha**.
- 87 setup activations already exceeded the threshold at creation. They were not treated as automatic fills.
- Session filter not applied to this P2 result; recording this is necessary for model provenance.

## Execution rule validation — what can and cannot be claimed
**Validated within offline model against symbol metadata**:
- OrderCalcProfit and OrderCalcMargin **sampled at 5,539 M5 transitions** on the MT5 custom symbol; not recalculated at every fill.
- Lot min/max/step, position isolation (max 1), per trade max 1% budget, daily 3% and max 10% drawdown model, tick size normalization of SL/TP2 **away from entry**, stop-level distance, market order permission and symbol trade direction. Invalid conditions are rejected, not silently ignored.
- Estimated drawdown hard protection cannot guarantee limits during tick price jumps, slippage or actual fills.
**NOT validated against actual Exness order server**:
- Real Exness demo account login, authenticated Exness symbol trade-mode/contract/stops, OrderCheck/OrderSend retcodes, fill policy/partial fills, commission by account type, margin/stop-out at actual order time, live slippage, weekend gap fill, rollover/swap.
- No actual demo or live orders were opened. Imported Exness price history on HFM MT5 terminal does **not** constitute a validated Exness broker execution/backtest parity.
- Performance remains an **offline conservative research estimate**, not a deployed EA backtest.
- Historical USD high-impact news filter **was applied** using a pinned dataset in these P2 scenarios, unlike the prior P1 run. Do not silently disable it.

## Next required independent gates before production claims
1. Run a naturally delayed/batched M5 callback replay with deterministic as-of MTF oracle comparison (current March sampling had 0 naturally backfilled bars).
2. Obtain Exness **demo-only** account metadata for the specific intended account and symbol; validate `OrderCheck`, actual contract specifications and any account-specific commissions before claiming native execution parity.
3. Re-run training segments and the independent May25–Jan26 validation with broker-parity execution, commission and complete per-month MetaQuotes USD HIGH archive. 2023–2024 Exness historical ticks are currently unavailable.
4. Preserve untouched Feb26–Nov26 holdout until model logic and parameters are frozen.
5. No expectation of profit: current P2 March results remain **negative**.


## Authenticated Exness DEMO broker preflight readiness
- Added `V57_P2_Exness_Demo_Preflight.mq5`: **no OrderSend**, explicit demo-only guard, symbol trade mode/fill/order permissions, min/max lot, volume step, stop/freeze level, tick size, contract size, dynamic `OrderCalcProfit` and `OrderCalcMargin`, 1% minimum-lot risk refusal, and a broker `OrderCheck` request without sending an order.
- MetaEditor compiled the preflight script with **0 errors and 0 warnings**: https://github.com/ayabenz/mt5/actions/runs/52449470382.
- This script **has not been executed on an authenticated Exness DEMO terminal/account**; no native Exness order-server retcode was observed. The HFM-demo custom-symbol model is therefore NOT equivalent to validated Exness broker execution. Keep this gate pending rather than assuming an exact account commission, actual fill probability, or broker-native stop/market-mode eligibility.
