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

The CSV path **is not committed** and is not downloaded by the default workflow. Real input produces classification accuracy only; to compare net profit against Strategy 1, the next phase requires an order-free historical tick-level execution simulator with bid/ask, brokerage charges, news history, min lot, fixed 18,000 IDR/USD risk bound, 1% risk/order, 3% daily DD, 10% max DD, one-position limit and matching tester period. Training = Jan 2023–Apr 2025, validation = May 2025–Jan 2026, untouched holdout = Feb–Nov 2026. Never tune on holdout.

## Caveats
- XAUBot's published PF 2.64 is **not independently reproduced** on our feed.
- Upstream live `TradingModelV2` and separately trained `TradingModel` differ. Do not claim parity or paste live order code.
- The present smoke is **NOT an AI GitHub coding/research orchestrator**: that would need separate least-privilege GitHub App/Codex agent plus PR approval rules.
- This project requires demo forward testing and manual review before enabling any trading. No code here places orders.
