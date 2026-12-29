# V5.7 P3 — Buffered M5 callback fault-injection test

Date: 2026-12-29. Branch: `research/v57-signal-audit`.

## Evidence
- Successful workflow: https://github.com/ayabenz/mt5/actions/runs/52450546316
- Artifact: `v57-p3-callback-faults-52450546316`
- Pinned source: P2 successful Exness March 2025 as-of snapshot artifact from https://github.com/ayabenz/mt5/actions/runs/52448714663
- 5,539 closed-M5 as-of rows, 0 naturally backfilled rows in the original March run.
- SHA256 as-of input `81f89342b0156468c03518b5256e9e2581c4a64e51ad449ad1027c0823016b84`.

## Experiment
Deterministic seed 20250331. Retain every historically closed M5 snapshot and a **surrogate** BID/ASK derived from M5 close ±0.13 USD. Randomly suppress processing callbacks at probabilities 5%, 10% and 25%, buffering the complete ordered data until the next callback. Reprocess buffered history chronologically using the independent P2 Replay engine. Verify exact identity of **every emitted lifecycle event** (not only number of signals) against processing all callbacks.

| Injected callback suppression | Suppressed callbacks / recovered snapshots | Reference signal events | Exact recovery signature and all lifecycle rows | Difference when using latest-only processing |
|---|---:|---:|---|---:|
| 5% | 283 | 360 | PASS | 32 |
| 10% | 553 | 360 | PASS | 66 |
| 25% | 1,354 | 360 | PASS | 155 |

Largest observed catch-up queue lengths: 3, 4, 7 snapshots respectively.

## Important interpretation
- **PASS** proves the buffer-aware algorithm can replay complete, historically preserved closed M5 snapshots in order, even when delivery of the processing callback is suppressed.
- The 360 event count here is on **surrogate close-derived quotes**, not 386 events from the full tick-by-tick MT5 P2 oracle. These are different experiments and **should not be compared as live trade signals**.
- Raw intervening market ticks were *not* dropped in this experiment because the surrogate data are retained per M5. Actual full MT5 terminal downtime or lost ticks **cannot** necessarily recreate tick-level MISSED/TOUCHED/fill state from M5 candle snapshots.
- This test neither establishes live order execution, broker-exact slippage, crash recovery, nor profits.
- Untouched Feb–Nov 2026 Exness holdout remains unqueried.
- `main` and `ea-ci` remain unchanged.

## Next independent validation
May 2025 independent validation workflow: `.github/workflows/v57-p3-may-validation.yml`. This tests out-of-training signal and numerical level parity only, with **no strategy optimization**, **no execution model**, and **no reuse of March-only USD calendar for May**.

Native Exness demo OrderCheck remains pending a configured authenticated demo account, whereas no-send preflight MQL5 source already compiled in https://github.com/ayabenz/mt5/actions/runs/52449470382 .
