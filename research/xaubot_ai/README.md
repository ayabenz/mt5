# XAUBot AI research adapter — phase 1

**Status:** research integration only; no live bot, order gateway or broker connection.

## Provenance and scope
- Upstream: https://github.com/GifariKemal/xaubot-ai, **pinned** to commit `10301c8665443d2b83569840df65de49b6890cbe`; its MIT license applies to upstream code.
- The workflow checks out upstream only as a feature-engineering dependency in a no-secrets, read-only Ubuntu job.
- We invoke upstream `src/feature_eng.py::FeatureEngineer.calculate_all` on closed M5 bars. We explicitly whitelist 12 lagged/current-bar indicators; none of upstream's target columns or future swing labels are used as input.
- We train a *small separate XGBoost classifier* on chronological data with a **five-bar embargo** between training labels and test observations. The next-five-bar direction label is for classification research only, **not an executable trade signal**. Accuracy is not an estimate of net P/L.
- For each tested timestamp, feature values on the full series must match re-computation from that timestamp's historical prefix. **Any mismatch fails the workflow**, rather than introducing look-ahead.
- HMM, SMC future-pivot logic, XAUBot's `main_live.py`, its `TradingModelV2`, automatic retraining, Kelly risk engine and order execution are deliberately **not** imported yet.

## CI
Run: [XAUBot AI feature research (no orders)](../../.github/workflows/xaubot-ai-research-smoke.yml). The job uses deterministic **synthetic** bars and verifies runtime compatibility, causal feature calculation, a chronological ML split, and the absence of trade/PF/profit claims. Successful smoke **does not establish profitable backtesting**.

## How to compare using HistData
Native MT5 `.tkc` tick cache is **not** directly accepted. Export verified `XAUUSD_HISTDATA` M5 **closed bars** with monotonic **UTC close timestamps** and columns `time,open,high,low,close,volume`. Reject gaps/duplicate candles rather than quietly forward-fill them. Audit against the HistData tick manifest and preserve SHA256. Then run:

```bash
python research/xaubot_ai/experiment.py --upstream _vendor/xaubot-ai \
  --csv /path/to/verified_m5_utc_closed.csv --out output/xaubot-histdata-direction-research.json
```

A SHA256-checked converter is now available for the **existing audited normalized tick format** (the exact output of `scripts/prepare-histdata-mt5-utc.py`): `utc_timestamp_msc,bid,ask,source_volume` in `.csv.gz`. It creates bid-based M5 OHLCV, counts ticks as volume, records missing slots rather than filling them, and **drops the final bar whose close cannot be confirmed**. Provide the SHA256 of the gzipped file from its validated source manifest:

```bash
python research/xaubot_ai/ticks_to_m5.py \
  --input /path/to/verified_histdata_utc_ticks.csv.gz \
  --expected-sha256 YOUR_VERIFIED_GZ_SHA256 \
  --out /path/to/verified_m5_utc_closed.csv \
  --report /path/to/m5_aggregation_provenance.json
```

Important: real XAUUSD weekend closures and session pauses create legitimate missing five-minute slots. The current ML adapter **retains gaps, resets indicators at each gap, and excludes forward classification labels that cross sessions**. It never invents OHLC bars; the converter alone cannot prove full tick completeness. For robust generalization, multi-month training and rolling walk-forward remain necessary.

The CSV path **is not committed** and is not downloaded by the default workflow. Real input produces classification accuracy only; to compare net profit against Strategy 1, the next phase requires an order-free historical tick-level execution simulator with bid/ask, brokerage charges, news history, min lot, fixed 18,000 IDR/USD risk bound, 1% risk/order, 3% daily DD, 10% max DD, one-position limit and matching tester period. Training = Jan 2023–Apr 2025, validation = May 2025–Jan 2026, untouched holdout = Feb–Nov 2026. Never tune on holdout.

## Causal SMC structure research (phase 2)
- New `walk_forward.py` is **signal-quality analysis only**, not the upstream XAUBot trading strategy.
- Uses last 12 **previous completed M5** highs/lows to compute breakout-of-structure flags, range-position and normalized candle body.
- No future pivots, no zigzag / hindsight swing confirmation. Gap boundaries reset the 12-candle window, and no target label crosses a closure.
- Uses the same valid samples for baseline 12-feature XAUBot classifier and the 16-feature causal SMC ablation. Three fixed expanding chronological training/test splits at 40%/60%/80% are **within February 2025 training**, separated by a five-M5-bar purge.
- Accuracy and Brier are reported for each fold plus the naive majority baseline. **These are not profit factors**, and adjacent horizon labels overlap.
- HMM research is now isolated in a separate past-only filtered-state ablation; neither HMM nor SMC has been promoted to trading.
- The February 2025 artifact is not a multi-month independent out-of-sample test. Do not optimize thresholds or promote an EA based on it.

## Two-state filtered HMM market-regime ablation (phase 3)

- `hmm_walk_forward.py` models two latent regimes from closed M5 log-return and candle-range emissions. These regime states are **unlabeled**, not proven to mean 'trending', 'sideways', or 'profitable'.
- HMM model parameters and `StandardScaler` are fitted **only on a training prefix**, independently for each expanding chronological fold; five-bar embargo before each test window.
- Current and future test candles never participate in HMM training. The state probability feature is calculated by **forward recursion** of the Gaussian HMM (`P(state_t | observations <= t)`), never full-series `predict_proba`/backward smoothing.
- The state filter resets after gaps and missing candles. Only fully closed M5 candles and next-five-bar labels within the same continuous market segment are used.
- Two XGBoost variants are fit/evaluated on exactly the same valid test samples: original 12-feature XAUBot and XAUBot + two HMM state probabilities; compare both against a training-majority baseline.
- The HMM technique follows the broad feature family of XAUBot's regime detector, **not** its unverified trading rule, ensemble policy or real order execution implementation. No market regime is auto-traded.
- Results from a single February 2025 month must not be used to tune hidden states or pick a profitable model. Future work requires **contiguous multi-month training**, genuine out-of-sample validation, and bid/ask tick execution with historical USD news safeguards.

## Caveats
- XAUBot's published PF 2.64 is **not independently reproduced** on our feed.
- Upstream live `TradingModelV2` and separately trained `TradingModel` differ. Do not claim parity or paste live order code.
- The present smoke is **NOT an AI GitHub coding/research orchestrator**: that would need separate least-privilege GitHub App/Codex agent plus PR approval rules.
- This project requires demo forward testing and manual review before enabling any trading. No code here places orders.
