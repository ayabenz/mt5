# XAUUSD Strategy 1 — no-order M1/M5 daily signal coverage audit

Date: 2026-12-25. Development branch: `ea-ci`. No merge to `main`, no live or demo orders.

## User objective

Search opportunities on M1/M5 on each active trading day, respecting H1/H4 market context, with a research target +1% **net equity** per day. Signal discovery is not profitability evidence. **Never force daily order entry to meet an activity target.**

## Implementation

- `src/XAUUSD_HistData_DailySignalScanner.mq5`: independently compiled **tester-only, no-order** MQL5 scanner. Explicitly rejects non-tester contexts and requires `TechnicalOnlyNewsExemption=true`.
- Every new M1 and M5 closed candle computes EMA20/50 pullback/RSI14 setup against completed M15 and H1 EMA trend, reading H4 EMA context (currently observed but **not** a mandatory filter). ATR14 M5 is used for estimated SL=1.5×ATR.
- Each day counts raw signals, those within 08:00–20:59 server session with spread<=0.50, and those passing a conservative **minimum-lot** loss bound via `OrderCalcProfit` plus a fixed USDIDR=18,000 risk calculation, limited to <=1% of current tester equity.
- No position is opened and no trade-management code is present. The 1% test is a **minimum-volume affordability check**, not proof that a signal could be filled with a 1% max loss. Fee, margin, execution stop distances, USD high-impact news historical data, slippage and potential trade overlap are not fully simulated.
- `diagnostics/extract-xs1-scan-days.ps1` parses anonymized daily records into `output/xs1-daily-scan.json`, reconciles daily totals with final summary, counts weekend timestamps, and fails if data incomplete.
- CI `.github/workflows/xs1-daily-signal-scanner.yml` uses Windows MT5 tester, SHA256-bound verified HistData shards, 0-error MetaEditor compile and zero-trade MT5 reports.
- MT5 custom symbol `XAUUSD_HISTDATA` technical-only backtest. Source live broker execution economics remain unvalidated.

## Validated results

CI workflow https://github.com/ayabenz/mt5/actions/runs/51695910284 — two Windows MT5 jobs and independent comparator **SUCCESS**.

| Metric | Contiguous Q4 2024 | Contiguous Feb–Apr 2025 |
|---|---:|---:|
| Tester ticks | 16,421,720 | 17,123,261 |
| M5 bars | 17,555 | 16,804 |
| M1 bars scanned | 87,748 | 83,981 |
| **Dates with some tick/bar observations** | 78 | 74 |
| Weekday dates with tick/bar observations | 65 | 61 |
| **Weekend dates with observations** | **13** | **13** |
| Days with >=1 raw M1 or M5 setup | 73 | 66 |
| Days with >=1 session+spread-qualified setup | 59 | 52 |
| **Days with >=1 session+spread+minimum-lot-risk-qualified setup** | **57** | **37** |
| Raw M1 setups | 2,850 | 2,952 |
| Raw M5 setups | 797 | 717 |
| Session+spread M1 setups | 1,332 | 555 |
| Session+spread M5 setups | 380 | 125 |
| Minimum-lot-risk M1 setups | 799 | 335 |
| Minimum-lot-risk M5 setups | 259 | 83 |
| Executed orders | **0** | **0** |

- Qualified opportunity day coverage divided by *observed weekdays*: **57/65=87.7%** Q4 and **37/61=60.7%** Feb–Apr. This is a conditional **signal coverage proxy**, not real broker tradability and not proof of positive P/L.
- Scanner captures 13 **weekend dates with at least one observed bar/tick** per window. The 78/74 denominator cannot be mislabeled as active weekday trading days. Such weekend records may be due to source time-zone/calendar conversion or ticks from the underlying history. **Their exact provenance and tradability require a separate audit before declaring clean history.** Signal/session qualification excludes Saturday/Sunday.
- No full historical USD news validation, and scanner does not model inter-signal exclusivity, order/fee/slippage/latency. No evidence that all qualified setups would yield valid realized trades.
- The prior run https://github.com/ayabenz/mt5/actions/runs/51695574955 completed, but totals by timeframe were mistakenly zero because PowerShell `Measure-Object` was used on ordered dictionaries. This was corrected to explicit per-day numeric aggregation with reconciliation and verified in the succeeding run above.
- No PDF/source material from expired past uploads was necessary; GitHub branch was source-of-truth.

## Decision

**We have confirmed substantial signal availability but have NOT confirmed positive trading expectancy or +1% net daily equity returns.** The current original EA is known to lose money in contiguous training and must not be promoted. The scanner should remain no-order and technical-only.

Next: audit 13 observed weekend timestamps against raw source timezone and historical calendar; then construct an **offline signal-labeling study with future outcome labels used solely for evaluation, never as entry features**, including spread, high-impact news, minimum lot, trading-session and unique-day coverage. Report win/loss R expectancy on a contiguous training window and test a strictly predeclared signal hypothesis; do not optimize on validation/holdout. Risk stays 1%/trade, 3% daily DD, 10% total DD.
