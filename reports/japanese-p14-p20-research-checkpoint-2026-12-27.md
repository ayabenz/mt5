# Japanese P14–P20 research checkpoint — 2026-12-27 (UTC)

**Research-only. All trading remains disabled. No merges, no validation or untouched holdout.**

## Immutable evidence

- [P14 28-month training manifest audit](https://github.com/ayabenz/mt5/actions/runs/52055694430): 28/28 source manifests, 115,816,857 raw Dukascopy bid/ask ticks. Three quote-free UTC weekdays require holiday-calendar review (2023-04-07, 2024-03-29, 2025-04-18). Monthly hashes are verified, but intraday continuity and historical broker parity are **not** certified.
- [P15/P16 March 2024 archived tick replay](https://github.com/ayabenz/mt5/actions/runs/52056266470): 0 executable primary trades using IDR 6m model because 0.01-lot stop-risk is greater than 1% budget; 2,733,576 source ticks.
- Segregated hypothetical IDR 10m diagnostic for March 2024 (same 1% risk): Renko 136 trades PF 0.9611 DD 7.30%; Ichimoku 36 trades PF 1.1421 DD 5.90%; Heikin-Ashi 139 trades PF 0.9569 DD 8.69%; engulfing 112 trades PF 0.8804 DD 9.09%. These are **not** actual approved funding scenarios or a candidate selection.
- [P15 continuous Jan–Feb 2023 checkpoint proof](https://github.com/ayabenz/mt5/actions/runs/52056023210): 17 unit tests passed, 473 cumulative tick Renko reversal signals, 0 trades, 341 minimum-lot rejections; account, daily/total DD locks, pending orders and brick state persist across month boundary.
- [P15 full 28-month tick run](https://github.com/ayabenz/mt5/actions/runs/52067534143): launched on authenticated 28 source months. **In progress at checkpoint**; no full-training PF or transaction count has been reported.
- [P17 read-only MetaEditor broker probe compile](https://github.com/ayabenz/mt5/actions/runs/52067803943): success, but compiler success is not a broker economics validation.
- [P17 preliminary terminal diagnostic](https://github.com/ayabenz/mt5/actions/runs/52068529102): HFM installation exposes min volume 0.01 and contract 100, but account currency is blank, returned OrderCalcProfit adverse losses zero and OrderCalcMargin unavailable (error 4758). Thus **authenticated HFM demo economic risk parity is not established**. Probe tooling has subsequently been updated to mark disconnected terminal metadata as unverified and preserve evidence without logging account balance.
- [P19 training-fold test and abstention CI](https://github.com/ayabenz/mt5/actions/runs/52067906678): four unit tests passed; P19 abstained because full-training checkpoint was still running. P19 retrospective fold summaries are explicitly not true independent walk-forward validation.

## Risk constraints

- Per-position loss <= 1% of equity; daily loss lock <= 3%; total drawdown lock <= 10%; broker minlot cannot be forced.
- Python model currently assumes IDR 6m equity, 100 oz/lot, 0.01 minlot, fixed Renko $2 brick and $4 stop plus $0.05 adverse exit slippage and $7 per-lot round-trip commission. This model requires ~IDR 74,160 to risk the smallest lot, exceeding its IDR 60,000 budget. These are **assumptions**, not historical HFM Demo OrderCalcProfit verification.
- Historical high-impact USD news and broker quote/fill/margin equivalence remain unverified. Python models are explicitly technical-only and no broker orders have been sent.
- P20 independent validation May 2025–Jan 2026 remains closed pending frozen candidate and verified training-only walk-forward. Feb–Nov 2026 holdout must not be used.

**No proven profitable strategy. No deployment approval.**
