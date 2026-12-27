# P14–P20 Japanese Indicators: tick-data research

**Status: RESEARCH ONLY / NO-GO.** This branch does not change `main` or the
autonomous agent branch. It never enables EA trading. Historical high-impact
USD news remains unavailable; all Python tests require the explicit
`technical_only_no_news=True` flag.

| Stage | Deliverable | Evidence and current limitation |
|---|---|---|
| P14 | 28 frozen training months `2023-01` to `2025-04`; per-month raw bid/ask/volume source, CSV schema check, chronological check, SHA-256 manifest, compressed upload/readback to a separate Drive folder | 1-month pilot and 27-month matrix launched; **monthly coverage not yet verified complete** |
| P15 | Sequential quote-driven Renko entries on following observed tick, bid/ask stops, slippage and commission | Synthetic unit tests + one-day tick research pilot; no broker order/fill/margin parity |
| P16 | Risk budget <=1%, minimum lot skip, 3% daily and 10% total equity stops | Test-validated conservative modeling; **actual OrderCalcProfit, stop-level, leverage and news parity missing** |
| P17 | Exact millisecond/side/brick event comparator for Python vs native MQL5 Strategy Tester | Requires real MQL5 tester journal. Compile alone is not parity |
| P18 | Four fixed hypotheses: tick Renko, Ichimoku TK, Heikin-Ashi flip, Japanese engulfing | One-day training pilot performed; ZERO executable trades due to sample and minimum-lot constraints; no PF conclusion |
| P19 | 28-month coverage and retrospective train-only walk-forward fold definitions | Fail closed until complete tick stream and broker parity; 4-fold prior proxy test abstained |
| P20 | Independent validation permissions only after frozen training strategy and technical signoff | **Not run**: validation May 2025–January 2026 locked; February–November 2026 untouched holdout never read |

## Audit evidence and assumptions

* Source input: Dukascopy XAUUSD tick CSV using `dukascopy-node@1.52.0`.
  The tick counts, market gaps and month hashes must be verified for every shard.
* Monthly archives are written under
  `XAUUSD/TICKS_TRAINING_V1/YYYY-MM/ticks.csv.gz` and `manifest.json` on
  the isolated Drive remote. Existing remote content must not be silently replaced.
* P15 assumes a configurable contract size and FX conversion for diagnostics,
  not a verified broker specification. Slippage is adverse; trade must be skipped
  if the minimum volume exceeds 1% equity risk. It is not a production order engine.
* P18 closed-M5 indicators are only available at the *end* of their completed bar.
  A decision cannot be executed before the next actual quote tick.
* Training sample, synthetic tests, and compile results **cannot** establish a
  profitable trading edge. No demo or real account orders have been transmitted.
* P20 cannot run until strategy selection is frozen, P19 passes, actual MQL parity
  and broker-volume/margin verification pass, and USD historical-news treatment
  is documented. Holdout remains untouched.

## Workflows

* `.github/workflows/japanese-p14-tick-archive.yml` — training month pilot and rerun.
* `.github/workflows/japanese-p14-batch.yml` — 27 remaining months,
  `max-parallel: 2`.
* `.github/workflows/japanese-p15-p20.yml` — 12 regression tests, one-day
  tick pilot and protected validation gates.

## Updated empirical findings (training-only)

- 28/28 monthly tick manifest records checked from isolated Drive; **115,816,857** total source ticks, with daily counts reconciling to raw manifest totals.
- Three UTC weekdays with no recorded quotes require market-calendar review: 2023-04-07, 2024-03-29, and 2025-04-18. This is not evidence of missing ticks during an open market until the session calendar is checked.
- March 2024 replay at assumed starting equity IDR 6 million: 0 executable trades for all four strategies, predominantly minimum-lot rejections.
- Assumed 0.01 lot Renko $4 stop plus $0.05 adverse exit slippage and commissions requires IDR 74,160 stop budget vs IDR 60,000 maximum at 1%. **Never increase lots or risk** to bypass rejection. Actual broker specs and OrderCalcProfit remain unverified.
- `p15_continuous_renko.py` is a research-only state machine; `p15_continuous_month.py` verifies full source gzip against monthly SHA256 while processing one adjacent training shard into the next checkpoint. One segment at a time is not an independent OOS evaluation.
- Data quality checks and intermediate risk/strategy tests do not imply profitability. Validation and holdout remain locked.
