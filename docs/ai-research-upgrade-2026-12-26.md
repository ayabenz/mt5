# Autonomous strategy improvements — 2026-12-26

The agent uses two separate paths for designing a research hypothesis:

1. Quotum model via `QUOTUM_API_KEY`, `QUOTUM_API_ENDPOINT`, and `QUOTUM_API_MODEL`. The request now sends compact diagnostic context and uses shorter transport deadlines, with no credentials or raw HTTP response logged on errors.
2. If Quotum cannot return an accepted safe JSON proposal, a **reviewed, structurally diverse `expression_v1` fallback** replaces repeated legacy RSI/EMA sweeps when the generation grammar allows it. Reviewed examples include ROC momentum, Bollinger reentry, channel breakouts, mean-reversion, and volume impulses. All still pass the same candidate validation, duplicate detection, and protected risk simulator.

Recent shadow-trade diagnoses include fixed UTC-session partitions and descriptive in-sample ATR terciles. These are exploratory observations, **never trade filters selected by retrospectively maximizing PF**. Training champion rankings are informational only; no strategy is promoted on them. Frozen independent validation and untouched holdout protections remain.

The dedicated `ai-quotum-smoke.yml` performs one minimal catalog query and one small chat completion (only if the catalog is reachable), with categories reported without secrets or response bodies. Provider-reported 256K context for this particular Officina model must not be confused with 1M contexts offered by *other* models. Infrastructure success does not imply profitable trading.
