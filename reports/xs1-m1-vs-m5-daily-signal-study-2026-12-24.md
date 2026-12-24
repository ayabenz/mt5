# Strategy 1 — M1 Entry vs M5 Entry feasibility (2026-12-24)

Branch: `ea-ci`; baseline unchanged, no `main` merge, no real/demo trades.

## User goal

Look for XAUUSD trading signals **every trading day** on M1/M5, with aspirational **+1% net daily equity**. This is a scan-coverage objective, **not permission to force opening positions daily**, waive news/spread filters, exceed 1% risk/order, 3% daily DD, 10% max DD, or assume daily profits.

## Isolated implementation

`src/XAUUSD_HistData_Scalper_M1Entry.mq5` derives from original `XAUUSD_HistData_Scalper_IDR18000.mq5`; entry evaluation on each new M1 bar using only completed shift=1. M1 EMA20/EMA50 and RSI14 confirmation; M5 and M15 EMA20/50 directional agreement; M1 last completed candle pullback to EMA20 and close through EMA20 in direction of trade. **M5 ATR14 is retained for SL distance 1.5×ATR** to avoid unconservatively tight M1 stops. All original protections/position management and USDIDR risk-bound assumptions are identical. Original H1 strict directional filter is not mandatory in this *research variant*; M5+M15 are mandatory. Limit remains one position for the entire symbol. News filter is explicitly technically exempted only for these historical tester reports.

Test workflow: https://github.com/ayabenz/mt5/actions/runs/51594802688

Four MetaEditor+MT5 tests and comparator **SUCCESS**, same HistData input per paired test.

| Training period | Baseline M5 trades | Baseline net IDR | PF | Max equity DD | M1 entry trades | M1 net IDR | PF | Max equity DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| February 2025 | 27 | -103,626.30 | 0.84 | 6.26% | 40 | -358,132.53 | 0.64 | **10.02%** |
| Contiguous Q4 2024 | 70 | -595,447.33 | 0.57 | 9.96% | 36 | -597,166.33 | 0.31 | 9.99% |

M1 increased executed trades in February but **reduced** executed trades across contiguous Q4, because more frequent entry evaluations can alter fill/position availability, lockouts and trading sequence. More signals ≠ more trades every day. The automated report has no **unique trading-day coverage** or daily equity curve; do not infer M1 guaranteed daily engagement.

**Decision: reject M1 research EA for automated trading deployment.** No profit edge found, PF and DD worsen, February breaches maximum 10% ceiling.

## Best next implementation

A **signal-only multi-timeframe scanner** (M1 and M5) that records separate candidate signal counts and **unique trading dates**, plus setup health (spread, session, ATR, RSI, M5/M15/H1 regime) **without submitting orders**. This can identify whether there are valid daily setups while preventing the losing variant from triggering live entries. Distinguish:
- raw setup detected;
- all safety filters passed;
- tradable with minimum lot under 1% equity loss;
- executed trade and outcome.

After measurable daily signal coverage, design and test a different entry model separately with preserved risk bounds, ideally across contiguous training and freeze prior to validation. **Do not force daily order execution or claim +1% daily guaranteed.**
