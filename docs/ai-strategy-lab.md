# Autonomous AI strategy laboratory
Stage 1. An AI endpoint chooses a typed strategy JSON hypothesis in a bounded research grammar; if unavailable, a deterministic, nonduplicate candidate is selected instead. No model-generated code executes.
Stage 2. A no-AI-secret job reads verified Dukascopy bid/ask M1 source shards from only 2023, 2024, Jan-Apr 2025, builds completed M5/M15/H1 signals and runs the unchanged V3 simulator.
Stage 3. A separate publisher confirms risk/data boundaries and commits one immutable training JSON result directly to ea-ci (never main or EA).
One experiment per run; maximum 12 per dataset/research cycle, then stop. Independent yearly diagnostics reset capital and never count as a continuous backtest. Targets PF >=1.5, equity DD <=10%, >=300 transactions are not promotion approval. The script cannot access May 2025 onward, cannot live trade, compile a new EA, or alter 2%/5%/10% limits.
Model hypothesis grammar includes trend_pullback and trend_breakout with bounded closed-candle RSI/volume/body/trend filters. No optimizer or validation/holdout access is allowed in this stage. This is strategy research automation, NOT proof of profitable EA or MT5 tick parity.

## Authorized 2% / daily 5% campaign
The user-approved research regime is 2% maximum position risk, 5% daily equity loss stop, 10% maximum overall equity drawdown. Previous 1%/3% records stay immutable in research/strategy_experiments and never count toward the new 12-experiment campaign at research/strategy_experiments_risk2_dailydd5. Only new training runs with exact risk_policy metadata may be published there. Changes to risk parameters require explicit user authorization; no claims of improved expectancy can be inferred merely from a higher risk budget.
