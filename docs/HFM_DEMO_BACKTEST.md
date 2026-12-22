# HFM Demo — GitHub-hosted MT5 backtest

Server: `HFMarketsGlobal-Demo 4` (verify terminal connection). Account profile from HFM screenshot: **Demo Premium**, **MT5**, **leverage 1:1000**. Account currency **IDR** is supplied by the user, not visible in the screenshot. The displayed free margin is 1,000,000; it does **not** establish the account balance or the desired backtest initial deposit. Do not commit or disclose account IDs.

## Prerequisites

1. Use an **HFM MT5 DEMO** account only. Verify the exact Market Watch symbol (e.g. `XAUUSD`, `XAUUSDm`).
2. In GitHub repository **Settings → Secrets and variables → Actions**, create the following *secrets*:
   - `HFM_DEMO_LOGIN` — numeric demo account number.
   - `HFM_DEMO_PASSWORD` — demo trading password.
   Alternatively configure them on the restricted environment `hfm-demo-testing`.
3. Do not share account credentials in chat, issues, files, public workflow logs or commits.
4. Optional: require reviewers on environment `hfm-demo-testing` to control credential access.

## Running online without a VPS

Navigate to **Actions → MT5 compile and historical tests → Run workflow** on branch `ea-ci`.
Choose `run_backtest=true`, `test_period=training`, and the exact `hfm_symbol`. Set `deposit_idr` to the **intended simulated starting equity in IDR** (default 1,000,000 IDR, illustrative only; not inferred from free margin). Tester uses `Currency=IDR` and `Leverage=1000`.

Hosted runner installs MT5, compiles EA locally and runs the terminal with a transient config containing the demo account login, password, and HFM demo server. The config is deleted at the end of the run. No 24/7 trading is performed.

Training: 2023-01-01 through 2025-04-30.
Validation and untouched holdout are not enabled for hosted runs yet; do not optimize on holdout.

**Important limitations:**
- Broker connection, actual account currency, correct server name, historical real-tick availability and HFM demo access have NOT been verified by a running terminal yet.
- MT5 may need broker-specific terminal setup. No report = failed/unverified test.
- Current `AllowTesterWithoutNews=true` explicitly bypasses historical news filtering: result is a **technical-only** backtest, not full strategy validation.
- In a public repository, raw MT5 HTML reports may disclose account metadata, so the workflow does **not** upload them. It uploads only a redacted status JSON. This is NOT a substitute for a validated performance report.
- Verify real account currency is IDR in MT5 account details (not shown in the screenshot). Confirm exact symbol specifications, tick coverage, execution and realistic costs before interpreting results. Risk sizing uses account-currency values via `OrderCalcProfit`, and positions should be skipped when minimum volume exceeds the 1% risk budget.
- GitHub hosted runner is ephemeral and cannot deliver unattended continuous live demo forward trading.

If the job reports missing secrets, add them privately in GitHub settings. If the tester does not produce a report, investigate the broker connection and terminal journal securely without printing credentials.
