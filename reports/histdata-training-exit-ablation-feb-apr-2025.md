# HistData XAUUSD — Audit training exit variants (Feb–Apr 2025)

Source: completed GitHub Actions MT5 Strategy Tester artifact metrics from branch `ea-ci`. Data symbol: `XAUUSD_HISTDATA`; strategy EA: `src/XAUUSD_HistData_Scalper_V1.mq5`.

## Fixed testing assumptions

- Test months: February, March, April 2025. All belong to training (Jan 2023–Apr 2025). **Validation and untouched holdout have not been used for selection.**
- Initial balance per independently reset monthly run: IDR 6,000,000; risk 1% equity/order; max spread 0.50 XAUUSD price units; SL 1.5 ATR; TP RR 2.0; daily DD 3%; max DD 10%.
- MT5 `Model=4` requests real ticks, but tick provenance, timezone, actual broker costs, and execution transferability are not independently certified.
- Historical USD news filtering is **not validated** (`AllowTesterWithoutNews=true` for technical-only testing).
- All values below are from separate monthly backtests. **Summed net P/L and pooled gross-profit/gross-loss ratios are descriptive comparisons, not a continuous 3-month equity backtest.** Monthly drawdown values cannot be aggregated.

## Observed performance

| Exit rule | Feb trades | Feb net (IDR) | Feb PF | Mar trades | Mar net (IDR) | Mar PF | Apr trades | Apr net (IDR) | Apr PF | Summed trades | Sum net (IDR) | Pooled PF |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline (BE + trailing) | 30 | +172,787.00 | 1.28 | 30 | -323,011.52 | 0.54 | 2 | -19,258.14 | 0.66 | 62 | -169,482.66 | 0.878 |
| Static SL/TP (no BE/trailing) | 26 | +110,510.41 | 1.14 | 26 | -133,270.97 | 0.84 | 2 | -99,046.98 | 0.00 | 54 | -121,807.54 | 0.929 |
| Break-even only | 28 | +217,026.26 | 1.35 | 29 | -364,919.02 | 0.44 | 2 | -57,469.25 | 0.00 | 59 | -205,362.01 | 0.847 |
| Trailing only | 28 | +109,083.96 | 1.16 | 28 | -250,897.84 | 0.66 | 2 | -19,258.14 | 0.66 | 58 | -161,072.02 | 0.890 |

Each pooled PF is computed from the sum of monthly gross profits divided by the absolute sum of monthly gross losses; values rounded to three decimals. No candidate achieved PF >= 1.0 over the pooled months. April sample (2 trades per variant) is too small to attribute significance to exit logic.

## Drawdown by month (max equity DD)

| Exit rule | February | March | April |
|---|---:|---:|---:|
| Baseline | 4.44% | 7.12% | 1.22% |
| Static SL/TP | 3.93% | 6.66% | 1.83% |
| Break-even only | 4.68% | 6.95% | 1.22% |
| Trailing only | 4.88% | 7.06% | 1.22% |

## Source evidence

- Baseline February: https://github.com/ayabenz/mt5/actions/runs/51513123213
- Baseline March: https://github.com/ayabenz/mt5/actions/runs/51511348887
- Baseline April: https://github.com/ayabenz/mt5/actions/runs/51512582458
- Static exit February: https://github.com/ayabenz/mt5/actions/runs/51519113561
- Static exit March: https://github.com/ayabenz/mt5/actions/runs/51519123639
- Static exit April: https://github.com/ayabenz/mt5/actions/runs/51519622772
- BE-only / trailing-only six-job matrix: https://github.com/ayabenz/mt5/actions/runs/51539094321

## Decision and next action

**Status: inconclusive/negative training evidence.** Preserve the production EA's current exits; do not cherry-pick a configuration from three observed months. Before expanding the training sample or running validation, verify:

1. `XAUUSD_HISTDATA` point, tick size/value, contract size, volume constraints, margin, stop-levels, and account-currency conversion used by `OrderCalcProfit`.
2. Spread source, simulated slippage, real broker commissions and overnight swap; `EstimatedRoundTurnCommissionPerLot=0` does not certify zero real cost.
3. Closed-candle MTF timing, server timezone, and historic economic-news exclusions. Maintain strict daily and overall drawdown protections.
4. Re-run a **contiguous training segment** with fixed parameters and separately retain monthly diagnostics; do not tune on May 2025–Jan 2026 validation or Feb–Nov 2026 untouched holdout.

No files from the original HistData native snapshot were modified. No real or live-demo orders were placed by these backtests.
