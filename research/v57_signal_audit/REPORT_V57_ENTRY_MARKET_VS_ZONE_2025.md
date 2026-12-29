# V5.7 paired entry experiment — market next tick versus EMA20 zone pullback
Date: 2026-12-29. Research-only branch `research/v57-signal-audit`.

## Objective and evidence
Use exactly the same V5.7 indicator activations (MAIN, COUNTER, ALT) and Exness historical quotes to compare trading *entry mechanics*, not just whether the indicator's SL/TP eventually gets touched.

- March verified successful run https://github.com/ayabenz/mt5/actions/runs/52458622012: 4,108,358 Exness BID/ASK ticks; 141 activations.
- July verified successful run https://github.com/ayabenz/mt5/actions/runs/52458628869: 3,971,078 Exness BID/ASK ticks; 140 activations.
- Source `research/v57_signal_audit/compare_v57_entry_modes.py`. MetaTrader 5 real tick model requested `Model=4`; restore Exness custom symbol snapshot verified using read-only Exness infrastructure. No real or demo orders were sent.
- Identical P0 original signal activation timestamp/direction and high precision P2 as-of SL/TP1/TP2/zone matched to P0 within half a 0.01 USD/oz tick. Post-activation ticks must have **later millisecond** timestamp.
- BUY market entry ASK / exit BID; SELL market entry BID / exit ASK. `market`: first executable next tick provided SL/TP have not already been invalidated. `zone`: only enter if executable quote falls within the original indicator's EMA20 pullback zone before SL/TP2 is independently reached.
- Entry eligibility horizon 24h after signal; holding horizon 24h after fill. At each quote, SL and TP2 terminate, TP1 is an intermediate observation. Every signal is separately evaluated and overlapping positions are permitted for this **diagnostic**, not a portfolio backtest.
- Historical spread is included; adverse `0.02 USD/oz` each side slippage and scenario commission `$3.50/lot/side` on an assumed price conversion `$100 per 1.0 USD/oz per lot`. This is **not a verified Exness account-specific commission**. PnL is normalized to initial distance to SL in R, based on observed executable quote (no broker order).
- No USD historical news/session exclusions or daily drawdown/one-position guards in either arm. Both arms use the same exclusions and costs.

## Results — March 2025
| Metric | Next-tick market | Wait executable zone |
|---|---:|---:|
| Signals | 141 | 141 |
| Entered | 137 (97.16%) | 79 (56.03%) |
| Closed | 135 | 77 |
| TP1 touched after entry | 97 | 31 |
| TP2 reached after entry | 77 | 22 |
| SL before TP1 | 38 | 46 |
| TP1 then SL | 19 | 8 |
| Positive net R closed | 78 | 23 |
| Average net R per closed | -0.06073 | -0.17021 |
| Sum of net R closed | -8.19837 | -13.10641 |
| Profit factor normalized R (NOT portfolio PF) | 0.85941 | 0.76441 |

Market arm: four entries invalid at first quote, one timeout, two still open at end. Zone: 59 signals reached TP2 *before ever filling zone*, three touched SL before entry, one timeout and two end-censored open.

## Results — July 2025
| Metric | Next-tick market | Wait executable zone |
|---|---:|---:|
| Signals | 140 | 140 |
| Entered | 139 (99.29%) | 82 (58.57%) |
| Closed | 139 | 82 |
| TP1 touched after entry | 115 | 47 |
| TP2 reached after entry | 93 | 36 |
| SL before TP1 | 23 | 34 |
| TP1 then SL | 21 | 10 |
| Positive net R closed | 94 | 37 |
| Average net R per closed | +0.14807 | +0.27007 |
| Sum of net R closed | +20.58185 | +22.14597 |
| Profit factor normalized R (NOT portfolio PF) | 1.45517 | 1.48647 |

Market: one entry invalid at first quote, two holding timeouts. Zone: 58 signals touched TP2 before returning to entry zone, two holding timeouts.

## Pooled descriptive statistics (not independently validated pooled portfolio performance)
- Total 281 signals.
- Market: entered 276 (98.2% of signals), closed 274, reached TP1 after entry 212, TP2 after entry **170**; pooled sum net R +12.38348, average R per closed +0.04520.
- Pullback zone: entered 161 (57.3%), closed 159, reached TP1 after entry 78, TP2 after entry **58**; pooled sum net R +9.03956, average R per closed +0.05685.
- **117 signals (59 March + 58 July)** reached TP2 before the zone method could obtain a valid pullback entry. Those are *no-fill opportunity losses*, not losing trades.
- The zone method's slightly higher pooled average R conditional on getting a fill is heavily selection-biased: 120/281 signals never entered. Direct better on March and slightly worse on July by average net R. Do not optimize or select from these two months alone.
- Profitability is NOT established; a previous portfolio-constrained March simulation had negative realized PnL. No exact Exness demo OrderCheck/OrderSend parity, broker-account commission or fees, news/calendar filtering or live slippage.

## Limitation to assess before production use
Time-based exit uses the first observed tick at/after 24h and priority is based on observed SL/TP2 at that tick, not guaranteed close at the exact 24h boundary if market is closed. This is a scenario assumption; gaps and broker execution could change outcomes.

Next research: evaluate entry-mode by MAIN/COUNTER/ALT and session, freeze rules, apply verified official USD high-impact calendar to all periods, and re-run on independent unexamined validation. Never optimize on untouched Feb–Nov 2026 holdout.

Original V5.7 indicator and all main EA/AI-agent branches remain unmodified.
