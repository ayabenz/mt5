# V5.7 P1 — Exness full-March 2025 research fill estimate

**Evidence**: https://github.com/ayabenz/mt5/actions/runs/52443962171
**Artifact**: `v57-exness-p1-month-52443962171`
**Scope**: March 1–31, 2025; Exness `XAUUSD_EXNESS` custom symbol; M15 signal driver with M5 source signals; requested MT5 Model=4 real ticks.

## Verified MT5/Exness infrastructure
- Snapshot restored with SHA256 and daily readback audit of the 2025–2026 native custom history.
- MetaEditor compiled research indicator and non-trading tick driver with 0 errors and 0 warnings.
- Strategy Tester report generated successfully; no broker orders opened.
- 4,108,358 serialized BID/ASK tick rows; 5,539 nonempty tick-derived M5 bars.
- 20 intervals between nonempty bars, including daily session gaps and weekend closures; do **not** classify empty bars as missing data without a trading-calendar comparison.
- 719 P0 event rows; MAIN 116, COUNTER 16, ALT 9 activations, EARLY 245 warnings.

## Research simulator evidence — NOT live/realized trading
- 25 zone-eligible **estimated** fills; 24 estimated positions closed; 1 ALT BUY position remains open at window end.
- 7 estimated net-positive closes, 17 estimated net-negative closes.
- 24 closed outcome types: MAIN SL=9, TP2=3; COUNTER SL=4, TP2=3; ALT SL=4, TP2=1.
- Starting simulated account 10,000 USD. Ending **realized-only** equity 9,641.03 USD; estimated closed P&L **−358.97 USD**. Do not equate this with final marked-to-market equity because an ALT BUY remains open.
- Maximum observed marked-to-market drawdown: 7.6661% under this simplified model.
- 87 setup activations already beyond the ATR threshold on creation. These are not eligible to be relabeled as profitable fills.
- Optimistic cost assumptions: commission set to **0** (broker commission unverified); adverse entry and exit slippage parameter **0.02 USD/oz** each; observed quoted spread already accounted for through BID/ASK.
- Uses one sampled OrderCalcProfit per-lot coefficient at initialization; later `OrderCalcProfit` and `OrderCalcMargin` per-M5 sampling was implemented but **NOT part of this run**. It requires separate workflow evidence.
- Lot sizing based on available model risk budget, rounded down to min/step; skip below min lot. The strategy is not proven profitable or production-safe.

## Code and remaining audit requirements
- `simulate_p1_fills.py`: stream/process BID/ASK ticks, strict post-activation fill, no order placement, pre-trade <=1% equity risk, daily 3% and total peak 10% risk budget, one active position, checkpoint/resume, costs. In volatile gaps exact drawdown bounds cannot be guaranteed.
- `audit_tick_m5.py`: reconstruct bar availability, **not** indicator signal parity or omitted M5 signal recovery.
- `XAUUSD_MTF_V5_7_P1_Persistent.mq5`: optional persisted setup-state implementation. Separate two-session verification: https://github.com/ayabenz/mt5/actions/runs/52444640269 (resume_count 0 -> 1). Crash/restart during an unsaved operation remains untested.
- P0 indicator remains latest-closed-M5-only. **Historical missed-bar signal replay NOT implemented**; an actual as-of M5/M15/M30/H1/H4/D1 replay engine and independent signal parity suite are required before full strategy validation.
- News filter, precise broker commission, per-tick margin changes, and true MT5 execution parity remain unverified/not applied. No silent claims of news-filtered results.
- 2023–2024 Exness ticks are not in this snapshot. The initial training split can only be tested **partially** with available Exness.
- **Do not evaluate untouched Feb–Nov 2026 holdout or tune indicator parameters** using these preliminary metrics.

## Evidence interpretation
Source MAIN activation alone is often far away from the EMA-centered pending zone. Outcome observations `TP2_NO_FILL` and `SL_NO_FILL` cannot be treated as closed trades. The negative month under optimistic commissions is a reason for further entry-eligibility investigation, **not proof of the strategy's overall profitability or unprofitability**.
