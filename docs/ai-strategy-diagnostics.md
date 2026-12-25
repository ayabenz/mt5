# Autonomous strategy diagnosis and independent testing

## Trade-level diagnosis (train only)

A new candidate backtest stores aggregate `diagnosis` including stop-versus-take outcomes, realized average R, direction-specific performance, UTC entry-hour partitions, consecutive losses, entry-minute exits, gap stop count, rejection counters, and drawdown events. These are **observations**, not established causal explanations. Raw trade ledgers stay inside the isolated runner and are not committed to GitHub.

The same frozen training signals are also rerun with USD 7/lot/side commission and USD 0.10/oz slippage. The resulting `execution_cost_stress` block cannot alter the candidate or simulator risk policy. The AI architect receives a bounded subset of the latest reports' diagnostics when proposing its next hypothesis; legacy reports are labeled summary-only.

## Different structural entry hypotheses

- `volatility_squeeze_breakout`: prior M5 ATR at or below its trailing 60-M5-bar 30th percentile, followed by a completed close beyond the **previous** 12-bar price channel. Higher timeframe trend gates remain enabled.
- `liquidity_sweep_reversal`: current M5 candle takes out the **previous** 12-bar high/low and closes back inside. The H1 trend is deliberately opposite while M15 confirms the reversal direction. Existing momentum/RSI/ATR and risk guards still apply.

These are preapproved, reviewed and bounded Python entry modes, **not** arbitrary AI-generated executable code. Both use only completed candle information. Generations 5+ can explore them; older research reports remain immutable.

## Independent proof protocol

The Strategy Lab's test pipeline verifies non-repainting under synthetic forward data extension and future price-spike injections, diagnosis integrity, publisher integrity, unchanged 2%/5%/10% risk settings, and frozen candidate/historical validation isolation.

A **real market-data validation** is only triggered after a candidate passes PF ≥1.5, at least 300 training trades, positive net PnL, and maximum equity DD ≤10% without hitting the total-DD stop. The frozen strategy must be tested on May 2025–January 2026; no use of February–November 2026 holdout for selection. A training or synthetic test success is not a proven profitable strategy. Full MT5 tick parity, historical USD news handling, and demo forward testing remain separate missing proof stages.

The Strategy Lab and synthetic test runner never send real trade orders and do not alter MQL5 EA source code or the `main` branch.
