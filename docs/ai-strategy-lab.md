# Autonomous AI strategy laboratory
Stage 1. An AI endpoint chooses a typed strategy JSON hypothesis in a bounded research grammar; if unavailable, a deterministic, nonduplicate candidate is selected instead. No model-generated code executes.
Stage 2. A no-AI-secret job reads verified Dukascopy bid/ask M1 source shards from only 2023, 2024, Jan-Apr 2025, builds completed M5/M15/H1 signals and runs the unchanged V3 simulator.
Stage 3. A separate publisher confirms risk/data boundaries and commits one immutable training JSON result directly to ea-ci (never main or EA).
One experiment per run; maximum 12 per dataset/research cycle, then stop. Independent yearly diagnostics reset capital and never count as a continuous backtest. Targets PF >=1.5, equity DD <=10%, >=300 transactions are not promotion approval. The script cannot access May 2025 onward, cannot live trade, compile a new EA, or alter 2%/5%/10% limits.
Model hypothesis grammar includes trend_pullback and trend_breakout with bounded closed-candle RSI/volume/body/trend filters. No optimizer or validation/holdout access is allowed in this stage. This is strategy research automation, NOT proof of profitable EA or MT5 tick parity.

## Authorized 2% / daily 5% campaign
The user-approved research regime is 2% maximum position risk, 5% daily equity loss stop, 10% maximum overall equity drawdown. Previous 1%/3% records stay immutable in research/strategy_experiments and never count toward the new 12-experiment campaign at research/strategy_experiments_risk2_dailydd5. Only new training runs with exact risk_policy metadata may be published there. Changes to risk parameters require explicit user authorization; no claims of improved expectancy can be inferred merely from a higher risk budget.

## Autonomous Research Manager — multi-generation loop

- **Inspect:** Read the immutable 12-result preceding campaign. Recompute and publish its audit from source reports, not AI prose. Historical campaign 1 stays at `research/strategy_experiments_risk2_dailydd5/`.
- **Diagnose:** Record PF, trades, net PnL, drawdown and whether any training-only candidate meets the first gate. A poor result is evidence, never authorization to increase position risk or discard losing periods.
- **Redesign:** For generation 2 use preapproved closed-candle EMA retest and 6-candle channel breakout. Generation 3 adds 12-candle breakout and ATR-scaled impulse momentum. From later generations the approved finite grammar can be explored for nonduplicate hypotheses; arbitrary model source code is not executed.
- **Experiment:** Run each new candidate with the frozen Dukascopy M1 bid/ask source and 2% per-trade / 5% daily / 10% total drawdown policy. Each generation is limited to 12 training experiments. No validation/holdout query is part of selection.
- **Publish:** Independently verify the previous campaign audit and current report before committing JSON under `research/strategy_campaigns/generation_NNN/`. Reports are immutable and retain per-generation numbers, chosen parameters, and risk-policy provenance.
- **Continue:** An experiment can automatically dispatch the next one within the same campaign. On campaign completion, the **hourly pinned scheduler** decides whether to open the next generation. Only **one new campaign per UTC day** may start. Failure is fail-closed; watchdog only retries an allowlisted transient infrastructure failure once.
- **Validate:** A profitable-looking *training* candidate is **not** proof of profit and may not be promoted automatically. Independent chronological validation, MT5 real-tick parity, historical USD news, and demo forward tests are required before approval. The current strategy manager does not yet automate all those stages.
- **Stop reasons:** Insufficient source evidence, API/CI failure, budget limit for the day, exhausted approved strategy grammar, or failure to meet independent evidence standards require safe pause/diagnosis; none authorize force-trading or unverifiable claims.

The system is intended to keep researching without chat prompts when new safe hypotheses remain. There is **no guarantee** that a profitable EA will be found, and reaching a training PF target cannot by itself satisfy the goal.

## Continuous campaign transition (2026-12-26)
The daily UTC campaign-start throttle has been removed at the user's direction. After a 12th experiment is published, the next generation is dispatched immediately. The hourly scheduler remains a recovery watchdog, independently rechecking complete audits. The 12-result cap is **per immutable campaign**, not a global research stop. Model-generated code, validation/holdout optimization, duplicate experiments, or risk-limit changes are still prohibited. Continuous research does not guarantee positive expectancy; if approved causal research hypotheses are exhausted or execution fails, the system must fail safely rather than generate fictitious results or orders.

## Quotum AI provider configuration (2026-12-26)

All AI calls in the Strategy Lab, research planner, and bounded patch-proposal workflow use the same GitHub-managed configuration:

- Repository secret `QUOTUM_API_KEY` supplies the bearer token. Never commit or print the token.
- Repository variable `QUOTUM_API_ENDPOINT` supplies an HTTPS OpenAI-compatible API URL, such as a base `https://provider.example/v1` or the complete `https://provider.example/v1/chat/completions` endpoint. The client appends `/chat/completions` only when absent.
- Repository variable `QUOTUM_API_MODEL` supplies the exact provider model identifier.

The separate `AI_ENABLED` repository variable must remain `true` for the general research controller, whose model requests are evidence-triggered. Configuration errors fail closed, while the Strategy Lab can still choose a previously approved deterministic hypothesis; it does not silently use the old provider. HTTP redirects are disabled for requests carrying the API key.

This integration assumes a Chat Completions-compatible response `choices[0].message.content`. It cannot assert Quotum connectivity or model access until an actual endpoint call succeeds in GitHub Actions. All strategy proposals remain typed JSON and must pass the existing risk, training-only, and source-provenance gates.
