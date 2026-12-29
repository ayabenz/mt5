# V5.7 P3 — Full-July 2025 clean signal/price parity validation

Date 2026-12-29; `research/v57-signal-audit`; indicator only, no trading.

## Evidence
- Independent frozen-code validation run https://github.com/ayabenz/mt5/actions/runs/52453828962 **SUCCESS**.
- SHA256-verified Exness native custom-symbol database on MT5 demo terminal.
- 2025-07-01 through 2025-07-31, M15 tester requested Model=4 (Every tick based on real ticks).
- 3,971,078 historical bid/ask tick records (eight decimal places preserved) and 6,017 strictly closed M5 snapshots.
- Six closed as-of timeframes: M5/M15/M30/H1/H4/D1 using `iMA/iRSI/iADX/iATR`, closed-bar S/R snapshots and independent `replay_v57_p2_asof.py`.
- **415 independent replay activation/EARLY events matched 415 oracle indicator events, 0 extra, 0 missing**. Matching covers tick timestamp and direction; numerical price/bar checker PASS for signal M5 bar timestamp, zone low/high, SL, TP1, TP2 with tolerance 0.00501 USD/oz.
- Exactly one setup occurred in the conservative half-tick threshold-ambiguity band and was classified fail-closed. No naturally backfilled callbacks were found on this month.
- **This run used frozen code after the May and June precision fixes. No code or signal rules were tuned based on July.**
- Artifact: `v57-p3-july-validation-52453828962` (as-of MTF CSV, source and replay signal CSVs, parity and numerical-level JSON, M5 audit and compiler logs).

## Context — why July is the clean replay-parity slice
- May 2025 initially failed 378 oracle vs 379 replay events (one spurious ALT); corrected via half-symbol-tick conservative entry threshold abstention. Successful regression https://github.com/ayabenz/mt5/actions/runs/52451379841: 378/378 matches.
- June 2025 initially missed one MAIN because raw ASK was truncated to `_Digits` in tick export; preserved 8-digit prices; successful regression https://github.com/ayabenz/mt5/actions/runs/52453097246: 372/372 matches.
- Both May and June have been used for debugging and are **not clean/untouched validation anymore**. July is the first new independent parity validation with the fixes frozen.
- March 2025 training regressions held 386/386 with unchanged negative trading-model results; original fee/news stress P&L estimates remain -155.23 and -199.30 USD closed-only. Do not assume July trading performance.

## Remaining hard gates
1. Verified historical as-of **signal parity** does NOT establish MT5 native Exness `OrderCheck`/`OrderSend` retcodes. No Exness login or real/demo order was executed. The no-OrderSend Exness preflight script compiles but has not run on Exness demo server.
2. Full close-to-close callback buffering fault injection was validated on March 5,539 snapshots with **surrogate** quotes (5%, 10%, 25% artificial callback skips), not actual lost tick reconstruction. The July month recorded **0 naturally delayed/backfilled M5 snapshots**.
3. No July USD high-impact historical calendar was exported; do not claim July filter-enabled P&L. The pinned 42-event calendar currently covers only March 2025.
4. No July commission, margin, stops, slippage or profit-factor inference. This is a strict non-trading signal parity validation.
5. Untouched Feb–Nov 2026 holdout remains unopened for optimization. Available Exness source dataset begins in 2025, so 2023–2024 training remains unavailable from this source.

## Next priority
Setup an authenticated Exness **demo-only** `OrderCheck` integration with account-specific symbol specifications and 1% risk, but do not send any orders. Independently archive May–July high-impact USD releases before carrying trading-economics validation onto those months. No merge to main; no strategy tuning on holdout.
