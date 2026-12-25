# Low-risk full-training diagnostic shadow simulation

A candidate is tested **twice** on exactly the same approved M5 signals (January 2023–April 2025) and execution costs:

1. **Trading-policy simulation**: maximum 2% equity risk per trade; 5% daily loss protection; 10% maximum total equity drawdown. This is the ONLY result eligible for training approval gates.
2. **Shadow diagnostic simulation**: exactly **0.1%** equity risk per trade. A synthetic fractional lot is used even when its size is below the broker's minimum, so the full training period can be studied without signal censorship caused by minimum-lot rejection. Drawdown breaches are recorded but do not block later research entries. This is a statistical counterfactual, **not an executable trading plan**.

Both use the unchanged signal, SL/TP distance, commission and slippage. The shadow run records full-period trade count, PF, maximum equity drawdown, net PnL, accepted and rejected signals, and trade-level aggregates such as expectancy in R units, win fraction, entry-hour direction and exit reasons. Only summaries, not the private underlying market dataset or trade ledger, are committed.

**Never compare nominal net PnL of 0.1% and 2% simulations as if they were equivalent investments.** Use trade count, R-multiple and period coverage to diagnose signal quality. 0.1% mode cannot demonstrate real execution feasibility, as it ignores minimum lot granularity and drawdown stops. It cannot satisfy the training promotion gate, independent validation, MT5 real-tick parity or forward demo requirements.

The 2%/5%/10% production-risk policy remains unchanged in the MetaTrader EA and primary backtest. No validation or holdout market data is used for hypothesis development.
