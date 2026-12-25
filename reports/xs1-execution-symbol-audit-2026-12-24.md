# XAUUSD Strategy 1 — execution specification audit (2026-12-24)

## Status
**Warning / unresolved.** Read-only MT5 Demo4 diagnostic compile and workflow completed, but execution specification equivalence **has not been established**. No live/demo orders sent; no production strategy parameter changed.

- Workflow: https://github.com/ayabenz/mt5/actions/runs/51553086856
- Audit EA: `diagnostics/XS1_Symbol_Spec_Audit.mq5`
- Result artifact: `xs1-broker-spec-51553086856`
- Dataset: existing 47-month HistData custom-symbol state, independently restored with checksum checks.

## Measured symbol fields

| Field | HFM Demo4 XAUUSD | XAUUSD_HISTDATA (terminal audit) |
|---|---:|---:|
| `SYMBOL_POINT` | 0.01 | 0.01 |
| `SYMBOL_DIGITS` | 2 | 2 |
| `SYMBOL_TRADE_TICK_SIZE` | **0.01** | **0.00** |
| Contract size | 100 | 100 |
| Volume minimum | 0.01 | 0.01 |
| Volume step | 0.01 | 0.01 |
| Volume maximum | 60 | 60 |
| Trade calc mode | 2 | 2 |
| Stops level (points) | 30 | 30 |
| Freeze level (points) | 8 | 8 |
| Profit / margin currencies | USD / USD | USD / USD |
| Live symbol quote observed | Yes | **No** |

The research symbol was registered on a fresh Demo4 terminal after restoring its historical files. A `tick_size=0` at this stage may reflect incomplete custom-symbol registration or missing live quote, and **cannot be assumed to represent the specifications used inside historical Strategy Tester runs**. Real tick replay in historical tests was previously demonstrated, but the exact tester-agent symbol properties at entry have not yet been captured.

## `OrderCalcProfit` and margin limitations

- Diagnostic scenario was **0.01 lots** and **US$1.50 adverse XAUUSD price move**.
- HFM terminal `OrderCalcProfit` returned success but a near-zero numeric result, inconsistent with the expected nonzero notional loss from contract size 100; this is **not validated risk conversion**.
- HFM `OrderCalcMargin` returned false, error **4758**.
- Research terminal had no current quote, so its `OrderCalcProfit` and `OrderCalcMargin` scenarios were **not attempted**, and no broker-vs-research conversion comparison is possible from this run.
- Neither broker's actual commission, swap, nor slippage was measured.
- No assumptions about the demo account currency should be inferred.

**Do not silently modify contract or tick-size parameters of the working historical dataset** until the tester context is inspected; unintended symbol changes could invalidate earlier backtests.

## Next engineering steps

1. Instrument read-only EA diagnostics **inside MT5 Strategy Tester OnInit** (not just the fresh terminal) to record tick size, contract size, min lot, trade calc mode, profit currency, and `OrderCalcProfit` for **fixed valid entry/SL test quotes**.
2. Fail closed when `SYMBOL_TRADE_TICK_SIZE <= 0`, invalid tick value/conversion, or `OrderCalcProfit` yields a non-loss on an adverse price move. Confirm the guard does not alter the existing baseline after successful tester verification.
3. Compare current `XAUUSD_HISTDATA` tester scenario against HFM demo symbol properties **without** claiming that historical fills reproduce the broker.
4. Confirm commission, slippage, time zone and incomplete historical USD news filtering before extending training or interpreting profitability.

This audit does not support any change to EMA, RSI, ATR, stop-loss, spread limit, BE, trailing, risk 1%, daily DD 3%, or total DD 10%.
