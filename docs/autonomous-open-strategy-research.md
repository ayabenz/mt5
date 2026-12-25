# Autonomous Open Strategy Research — Quotum (experimental)

## Objective
Expand strategy research beyond eight prewritten entry templates. The Quotum model can propose **novel indicator formulas**, arbitrary nested long/short boolean expressions from safe signal primitives, multiple timeframes (M5, M15, H1), and bounded ATR stop / target policies. The proposal is a JSON strategy program, never executable source code. Runner tests and risk constraints remain trusted, versioned code.

## Research and references
The planner reads **every result from the preceding and current research campaigns** (rather than the previous eight only), including aggregated transaction diagnostics. It may load public GitHub indicator-repository metadata through a read-only search and passes official MetaQuotes references to the model. External links, GitHub stars, repository READMEs, and model-generated claims do **not** prove profitability and are not executed or installed.

Known reference entries:
- https://www.mql5.com/en/docs/indicators
- https://www.mql5.com/en/docs/indicators/icustom
- https://www.mql5.com/en/docs/series/copybuffer
- https://github.com/TA-Lib/ta-lib
- https://github.com/twopirllc/pandas-ta

External source code must be independently reviewed for correctness, provenance, licensing, lookahead/repainting, and simulator parity before introducing a new low-level primitive. The AI can already invent original combinations using a validated expression tree.

## Program format
`expression_v1` has exactly five top-level fields: `entry`, `indicators`, `buy_rule`, `sell_rule`, and `exit`.

Available indicator functions: EMA, SMA, RSI, ROC, z-score, Bollinger upper/lower, prior-channel Donchian high/low, volume SMA/ratio, and ATR. `kind: formula` permits recursively composing a new indicator from earlier same-timeframe indicator IDs or OHLCV fields via add/subtract/multiply/divide, strictly historical `lag`, and trailing rolling mean/std/min/max. No Python imports, evaluators, files, system calls, custom downloads, or shifts into future bars are accepted.

Boolean entry logic may combine `gt`, `lt`, `gte`, `lte`, `cross_up`, `cross_down`, `and`, `or`, and `not`. Indicator count, period, expression depth and node count are capped to prevent runaway computation. Higher timeframe features become visible **only at their candle close**, and custom strategies are tested against prefix-history non-repainting tests.

The exit policy currently supports **ATR-distance stop** (0.75–3.0× ATR) and **reward/risk target** (1–3 R) with protected per-trade 2% equity risk and daily/total drawdown limits 5% / 10%. True model-generated stateful or time-dependent exit algorithms are **not yet supported**; they require separate simulator risk and execution parity tests before activation.

## Context length and trust
The previous fixed eight-experiment cutoff was removed. The planner includes all reports from the current and immediately preceding generations, bounded by a 2.5-million-character request guard to prevent accidental oversized API payloads. This is a transport/cost safeguard, **not a claim that Quotum's configured model truly supports one million tokens**. Actual model maximum context and token billing must be verified from its provider documentation. Output budget is 2,400 tokens for structured strategy proposals; it is separate from input context capacity. Durable older results remain in the GitHub research audit and candidate records.

## Promotion and risk
No source URL, literature claim, or appealing training Profit Factor can promote a candidate. All candidates first run the same training Dukascopy bar-proxy simulator. The frozen training gate requires PF≥1.5, ≥300 trades, positive net PnL and equity DD≤10% without total-DD halt. Only qualifiers enter independent May 2025–January 2026 validation; untouched February–November 2026 holdout is never optimized on. Full MT5 tick-level parity, USD historical news, and demo forward testing remain required before any real deployment. EA source and main are not changed automatically by this research capability.

## Known limitations
This is substantial research freedom without running arbitrary untrusted code. Only currently implemented math primitives are executable; new lower-level indicator algorithms and more sophisticated exits must be added to the trusted engine with tests. The outcome cannot be guaranteed profitable. Repeated training exploration raises multiple-testing/overfitting risk even with large model context windows.
