# V5.7 Exness event smoke: 2026-09-14 to 2026-09-18

**Evidence:** https://github.com/ayabenz/mt5/actions/runs/52439650883
**Artifact:** `v57-exness-smoke-52439650883`.
**Status:** Completed: native snapshot SHA256 restore, Exness tick/readback audit, MT5 tester report, event logger.
**Model requested:** Every tick based on real ticks (`Model=4`), custom symbol `XAUUSD_EXNESS`, M15 driver. This is a non-trading observational run.

## Data readiness
- Native snapshot 2025-01 through 2026-12 restored, 24 months.
- Reconciliation audit reported **171,103,655 ticks** and **0 flagged months** through the snapshot's 2026-12-28 boundary.
- Existing source smoke tester returned report present, exit code 0; its separate status still reports that tick source was not directly verified *inside* tester.
- No Exness 2023-2024 source exists in this snapshot. Do not assert a complete 2023-2026 Exness test.

## V5.7 observed event counts
- Total raw event rows: **150**.
- MAIN: 22 ACTIVATED, 18 MISSED, 4 TOUCHED, 12 SL and 10 TP2 terminal status events.
- COUNTER: 3 ACTIVATED, 3 TOUCHED, 1 SL and 2 TP2 terminal status events.
- ALT: 11 ACTIVATED, 7 SL and 4 TP2 terminal status events.
- EARLY: 53 WARNING events.
- **17 of 53 EARLY warning events** found a direction-compatible MAIN activation within 60 minutes; median matched lag 15 minutes. This simple event association can reuse a MAIN for multiple EARLY warnings, hence is **not** a deduplicated conversion probability.
- Observed quoted spreads at activations were 0.24 or 0.26 in instrument quote currency per troy ounce, median 0.26. Event spreads are **not** full-tick spread distribution.

## P0 defect candidate to investigate before analyzing ALT
Among 18 MAIN MISSED events, **15 (83.3%)** occurred in the same timestamp second as the corresponding MAIN ACTIVATED event. Immediate MISSED on creation is suspicious because the current bar's high/low can include prices before the setup was created; the current setup management also evaluates distance from the EMA20-derived zone immediately. Whether this is correct must be decided by explicitly modeling the entry eligibility and touch/miss semantics on sequential bid/ask ticks. Do not interpret the 11 ALT setups as distinct, executable opportunities before replay parity and fill eligibility are established.

## Interpretation / guardrails
Terminal SL/TP2 status counts do **not** represent a trade backtest: fills are not modeled, entry eligibility is not enforced, repeated/unfilled setup outcomes may be counted, commission/slippage are absent and no lot sizing/drawdown protection is applied. No PF, realized win rate or profit is claimed. Future validation must:
1. Correct/setup a **separate diagnostic** tick replay with activation-time state; leave original V5.7 as frozen baseline.
2. Generate stable event ids and origin references, as-of HTF values, and complete intrabar tick sequencing.
3. Compare fixed vs baseline missed/ALT signals, then model fills including spread, slippage and position isolation.
4. Re-run on independent Exness snapshot restoration and longer non-holdout windows before applying any holdout evaluation.
