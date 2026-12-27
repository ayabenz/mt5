# Japanese indicator P7–P13 research gates

This branch is **research-only**. It does not merge or change the autonomous agent.
All market-data analysis remains inside the 2023-01 to 2025-04 training window.
No independent validation or untouched holdout data is read.

| Stage | Implemented | Proof / remaining blocker |
|---|---|---|
| P7 | Causal bid/ask tick Renko engine, first eligible tick timing, 72h reset | One-day Dukascopy reference agreement; **not** multiyear parity |
| P8 | Minimum-lot sizing diagnostic with tick-size loss plus commission | Broker volume/margin/tick-value parity via OrderCalcProfit still required |
| P9 | Matched-entry primary vs stress ledger audit and coverage counts | Gross/net causal cost attribution blocked when entries, exits or lots differ |
| P10 | Independent fail-closed approval gate; ignores V3 valid_for_ea_promotion flag | V3 applies **5%** daily drawdown, while policy requires **3%**, so it is rejected |
| P11 | Controlled rerun readiness gate | Multiyear, gap-audited bid/ask tick training source not yet available |
| P12 | Walk-forward readiness gate with prior 4-fold abstention | Cannot rerun on corrected tick simulator without P11 execution data |
| P13 | MQL5 tick-event and closed-M5 signal audit; orders permanently locked | MetaEditor compile can pass, but Python–MQL5 event parity **not established** |

## Non-negotiable criteria

- Promotion requires PF >= 1.5, >= 300 executed primary trades, max DD <= 10%, no DD halt.
- Risk per trade <= 1% equity; daily DD <= 3%; total DD <= 10%.
- Stop if minimum lot exceeds risk budget. Never upsize lots to meet broker minimum.
- Verify MQL5 `OrderCalcProfit` risk and margin using actual symbol specifications.
- Compare actual bid/ask tick event timestamps and first eligible execution quotes,
  including session boundaries, market gaps, UTC/broker-clock offsets, and commissions.
- Historical USD high-impact news dataset remains missing. Never silently certify it.
- Compile-only success is not event parity, broker parity, or trading approval.
- No real trades. `EnableOrders=true` is rejected in MQL5 `OnInit`.

## Source workflow

- `.github/workflows/japanese-p7-p13.yml`: unit tests, one-day tick sample,
  immutable P0/P5 artifact replay, matched trade accounting, fail-closed gate.
- `.github/workflows/japanese-p13-compile.yml`: actual Windows MetaEditor compile.

The per-trade cost delta for identical entries/exits/lots is **diagnostic**,
not a causal slippage attribution because the broker fill path is not verified.
