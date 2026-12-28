# XAUUSD Scalper V1 — March 2024 real-tick / M1 OHLC controlled comparison

**Verified:** [MT5 Windows tester run #52320493569](https://github.com/ayabenz/mt5/actions/runs/52320493569) and [independent report reconciliation #52321463678](https://github.com/ayabenz/mt5/actions/runs/52321463678) both succeeded.

**Method:** compile exactly unchanged `src/XAUUSD_Scalper_V1.mq5` (SHA-256 `cdd6a41c92ab9436cec229405ef8e489f6f0a731a9e00007cd733a710ea5b590`) and run on precisely the same March 2024 USD-denominated MT5 custom symbol with `RiskPercent=1.0`, `RewardRisk=2.0`, `DailyDDPercent=3.0`, `MaxDDPercent=10.0`, `MaxSpreadPrice=0.30` from source default, demo account (no live trading), M5. `AllowTesterWithoutNews=true` was deliberately set for technical-only diagnosis: high-impact USD news filter has NOT been historically tested.

Original Dukascopy observed Bid/Ask March quotes: SHA-256 `149a7f45e3d60a0db06de7ab9452e07d5498279d86453fffdb71b8a18b53fb57`; **2,733,576** observed ticks across **25 days with trading activity**. MT5 `CustomTicksReplace` and `CopyTicksRange` verified the count, timestamps and native historical readback. No synthetic interpolation added to the real-tick series.

| Metric | Every Tick Based on Real Ticks (Model 4) | One Minute OHLC (Model 1) |
|---|---:|---:|
| Bars M5 | 5,532 | 5,532 |
| Tester tick events | 2,733,576 | 110,441 |
| Original EA closed trades | **16** | **49** |
| Profitable exits | 9 | 26 |
| Losing exits | 7 | 23 |
| Win rate | **56.25%** | 53.06% |
| Net result | **−USD 3.56** | −USD 65.52 |
| Profit factor | **0.93** | 0.67 |
| Maximum equity drawdown | **3.77%** | 10.10% |
| MT5 recorded commissions | **USD 0** | **USD 0** |

The two closed deal ledgers were **independently reconciled** with their MT5 report totals. Only **8 entries** share the exact same timestamp (to second) and buy/sell direction. Of 16 real-tick entries, 8 are not present in the synthetic run; of 49 OHLC entries, 41 are not present in the real-tick run. **These are different trading paths, not 49 trades with prices retroactively replaced.** Position state, spread, SL/trailing stop ordering and drawdown lock state can all differ. The data do not isolate a single factor.

## Incremental fee assumptions (not validated HFM fee schedule)

The recorded commission is zero in both source MT5 reports. Hypothetically subtracting USD 7 per lot round-turn and extra slippage USD 0.05 per ounce at each entry and exit produces:

| Cost setting | Real tick net | M1 OHLC net |
|---|---:|---:|
| Original reported | −USD 3.56 | −USD 65.52 |
| +USD 7 / lot round-turn | −USD 9.02 | −USD 79.24 |
| +USD 7 / lot and USD 0.05 / oz slippage per side | −USD 16.82 | −USD 98.84 |
| +USD 7 / lot and USD 0.10 / oz slippage per side | −USD 24.62 | −USD 118.44 |

The above fee deductions use assumed contract size 100 oz/lot. They do NOT simulate different fills or a commission schedule verified for the broker/account.

## Findings and limitations

- The **real-tick data pipeline now works for one complete training month**, not merely one trading day.
- Synthetic OHLC produced more than three times as many trades, a larger loss, and exceeded the configured 10% drawdown protection threshold in report equity excursion. This comparison alone cannot establish which strategy execution would match the live broker.
- The real-tick sample was March 2024 and is already inspected training data; this is **not a fresh out-of-sample validation**.
- MT5's real-tick report's `History Quality` label was absent in the safe parser. Do not invent a value or claim 100% quality. A count match proves observed tick ingestion, not broker price or timestamp equivalence.
- SL-vs-TP reason metadata is not included in the sanitized deal ledger; don't infer those counts from profit signs. The strategy implements one TP, not TP1/TP2.
- No news/event calendar for historical USD high-impact filtering; no verified commission or slippage model; no fresh untouched holdout. **Live trading readiness remains blocked.**

Next research should be conducted on **additional, pre-declared training intervals**, then out-of-sample periods and demo forward testing after broker execution cost parameters and news data are independently verified. Preserve the EA baseline and all risk locks.

Artifact: `xs1-real-vs-m1-ohlc-march2024-52321463678` contains machine-readable `summary.json`, `execution-stress.csv` and `report.md`.
