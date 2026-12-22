# HFM MT5 demo — historical backtesting

This repository compiles the XAUUSD EA on GitHub-hosted Windows runners. Historical backtesting is **opt-in only** and requires a separate **self-hosted Windows** runner named `mt5-demo` with MetaTrader 5 installed and authenticated to an **HFM demo** account.

## One-time setup (private Windows host / VPS)

1. Install MT5 in a **dedicated writable directory** with MetaEditor, using portable mode. Never run this tester instance against a real account.
2. Log in to the HFM **demo** account *locally*, confirm its server and terminal connection, and load the desired gold symbol in Market Watch. The precise symbol may have a broker suffix; do not assume `XAUUSD`.
3. Set machine environment variable `MT5_HOME` to the absolute directory holding `terminal64.exe` and `metaeditor64.exe`. Restart the runner service after changing environment variables.
4. Install a self-hosted GitHub Actions runner with labels `self-hosted`, `Windows`, `mt5-demo`. Keep it isolated, non-publicly accessible and configured with limited OS permissions. A dedicated runner is essential because this workflow executes repository code.
5. For optional approvals, configure the GitHub Environment `hfm-demo-testing` with required reviewers. Do not expose demo login or passwords in commits, workflow variables or logs. Store credentials only in the local terminal's secure authentication setup or an approved secrets manager.
6. Make sure historical real-tick XAUUSD data is available from the demo server for the requested period. Missing history is not a successful backtest.

## Triggering

Open **Actions → MT5 compile and historical tests → Run workflow**, choose branch `ea-ci`, set `run_backtest=true`, `test_period=training`, and `hfm_symbol` to the actual Market Watch symbol. The other choices are `validation` and `holdout`. Do not use holdout while developing/optimizing parameters.

The default `run_backtest=false` compiles only on a GitHub-hosted runner and does **not** require HFM credentials.

**Important:** `configs/technical.set` explicitly sets `AllowTesterWithoutNews=true` for technical-only research. This bypasses live calendar checking in Strategy Tester; it does **not** backtest historical USD news filtering. Do not use these results to claim full strategy robustness. A verified historical news dataset and testable news-filter integration are needed for full validation.

## Security & interpretation

- Backtesting sends no orders to an external live account, but the self-hosted terminal must still be configured for demo only.
- Reports may contain broker/account metadata. Artifact access must be reviewed before running historical jobs in a public repo; consider a private repo and restricted environment. Historical artifacts expire after 14 days.
- Inspect the report for trades, market data quality, symbol specification, commissions, spread, order rejections and equity drawdown. Report presence alone is not evidence of profitable or valid testing.
- Live demo forward testing is **not** performed by GitHub Actions. Use a dedicated VPS with explicit operational approval.
- If `historical` remains queued, the `mt5-demo` runner is not connected/available.
