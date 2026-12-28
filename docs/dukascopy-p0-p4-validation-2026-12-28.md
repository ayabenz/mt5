# XAUUSD P0–P4 data, execution-cost, drawdown, and validation audit

**Branch:** `feature/dukascopy-mt5-cache`; source EA and `main`/`ea-ci` unchanged. Original Dukascopy M1 test run: [52273203231](https://github.com/ayabenz/mt5/actions/runs/52273203231).

## P0 — Verified observed Bid/Ask tick acquisition

[Successful pilot run 52298059305](https://github.com/ayabenz/mt5/actions/runs/52298059305).

- Training sample (not holdout): 2024-03-05 UTC, **157,030 observed source ticks** covering **1,380 active M1 minutes**.
- Original Dukascopy-node@1.52.0 CSV SHA-256: `520dc7b69d484e1075a434387fad36e5427c4fafa76ff72dc65055a65290285e`.
- Source checks: chronological millisecond timestamp, finite bid/ask, non-crossed quotes, day window, hourly/minute coverage.
- Frozen GitHub Actions cache key: `dukascopy-xauusd-observed-ticks-20240305-v1`; metadata and conversion input have separate checksums.
- A **full March 2024 training-month expansion** is implemented in [workflow dukascopy-full-month-real-ticks.yml](https://github.com/ayabenz/mt5/actions/workflows/dukascopy-full-month-real-ticks.yml). Its success remains a separate requirement; a one-day pilot is not a full-month result.

## P1 — Native custom-symbol real ticks proven (one day)

Pilot run [52298059305](https://github.com/ayabenz/mt5/actions/runs/52298059305) compiled MQL5 scripts on Windows and restored verified annual custom-symbol M1 history. `CustomTicksReplace` imported **157,030** original Bid/Ask quotes; fresh-terminal `CopyTicksRange` read back **157,030** with exact first/last millisecond timestamps. MT5 Strategy Tester nontrading control:
- `Model=4` (Every Tick Based on Real Ticks): **276 M5 bars, 157,030 processed ticks**.
- `Model=1` (1 Minute OHLC): **276 M5 bars, 5,520 generated ticks**.

Source-to-tester count agreement proves the one-day pipeline uses the historical tick population. It does **not** prove order-fill parity or profitable EA performance. MT5 quality label for real-tick control was blank in safe parser; do not invent percentage.

## P2 — Cost stress (incremental, not actual broker fee schedule)

[Workflow 52297795765](https://github.com/ayabenz/mt5/actions/runs/52297795765) succeeded in reconciling 67 original closed positions (2023–2026), 7.980 lots of all entry+exit deal-side volume, and original net result **-USD 176.92**. The implied contract size in the reported pairwise execution prices/P&L is 100 oz/lot; independently verified broker contract specs, commission schedule, and historical slippage remain missing.

| Extra assumed cost over already recorded deal costs | Recomputed net USD |
|---|---:|
| None | -176.92 |
| USD 7 per lot round-turn | -204.85 |
| USD 7 round-turn plus USD 0.05/oz per side slippage | -244.75 |
| USD 7 round-turn plus USD 0.10/oz per side slippage | -284.65 |

No quotes/fills were replayed for these cost variants; subtracting incremental fees from a fixed ledger does not model changed trade eligibility or real fill slippage.

## P3 — Exact daily vs total drawdown lock attribution

Four annual jobs and aggregator in [run 52297979258](https://github.com/ayabenz/mt5/actions/runs/52297979258) succeeded with the same EA entries and fixed risk parameters. The separate instrumented copy reproduced **24, 27, 8, 8** trades respectively. Risk-lock counters distinguish the two protections:

| Year | First 10% total-DD lock (tester time) | 3% daily-DD lock events | M5 bars blocked by total lock |
|---|---|---:|---:|
| 2023 | 2023-04-25 18:46:30 | 0 | 48,665 |
| 2024 | 2024-02-14 20:27:30 | 0 | 62,145 |
| 2025 | Never | 0 | 0 |
| 2026 | Never | 0 | 0 |

Total: 110,810 M5 bars rejected by total drawdown protection. Five-minute candle counts measure *observed market-data bar exposure*; multiplying by five minutes does **not** yield calendar uptime across market closures. Risk lock is an intended protective stop, not a CI defect; do not reset it to force trades.

## P4 — Evidence comparison and blocked promotion

[Evidence run 52298182064](https://github.com/ayabenz/mt5/actions/runs/52298182064), rerun after P1 success: `P4_VALIDATION_GATE evidence_tick=1 risk_years=4 cost=1 trading_promotion=blocked`.

This verifies P0/P1 quote-to-tester training-day tick parity, P2 cost-stress availability and P3 four annual lock reports while **explicitly withholding** any claim of real-money robustness. Further requirements: complete full-month real-tick pilot, actual multi-month strategy test on real ticks, broker contract and fees, historical high-impact USD news dataset/filter, truly untouched future evaluation window (2026 was inspected), and live demo forward test.

**No real-money orders, broker credential output, main-branch merge, or changes to AI agent workflow occurred.**
