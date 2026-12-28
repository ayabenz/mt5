#!/usr/bin/env python3
"""Hard gate between diagnostic M1-OHLC results and performance claims.

No synthetic or historically unverified source is labelled real-tick ready.
Returns a machine-readable audit even if readiness is blocked; --require-ready
causes CI failure when explicitly used as a promotion gate.
"""
import argparse
import json
from pathlib import Path

def evaluate(study):
    problems = []
    if study.get("status") != "complete":
        problems.append("study_incomplete")
    if study.get("years") != [2023, 2024, 2025, 2026]:
        problems.append("unexpected_evaluation_window")
    if study.get("source_observed_tick_spread") is not True:
        problems.append("no_observed_bid_ask_tick_history")
    if study.get("mt5_true_tick_history") is not True:
        problems.append("tester_not_proven_every_tick_real_ticks")
    if study.get("matched_mt5_raw_signals") != 8010:
        problems.append("raw_signal_audit_incomplete")
    if study.get("source_m1_unmatched_signals", 1) > 0:
        problems.append("historical_m1_signal_timestamp_gaps")
    if len(study.get("scenario_results", [])) != 4:
        problems.append("four_spread_scenarios_missing")
    # Source data is already inspected and cannot be used as untouched holdout.
    problems.extend(["history_quality_zero_percent_in_prior_mt5_tests",
                     "historical_high_impact_usd_news_filter_unverified",
                     "2026_holdout_already_inspected",
                     "broker_slippage_and_real_execution_costs_unverified"])
    return {
        "schema_version": 1,
        "status": "ready" if not problems else "blocked",
        "promotion_to_live_forward_test": False,
        "source_study_run": 52282241264,
        "trade_real_funds_allowed": False,
        "reasons": problems,
        "required_evidence_next": [
            "Observed XAUUSD bid/ask tick files with explicit timestamps and independent SHA-256 manifests",
            "Tick coverage, invalid-quote, duplicate/out-of-order, and gap audit per session",
            "MT5 custom-symbol CustomTicksAdd round-trip and real-tick Strategy Tester proof",
            "Broker-accurate spread, commissions, swap, slippage, symbol contract and timezone",
            "Historical high-impact USD events available to tester, with filter explicitly enabled",
            "New untouched future window and independent demo forward test",
        ],
    }

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--require-ready", action="store_true")
    a = p.parse_args()
    audit = evaluate(json.loads(a.input.read_text(encoding="utf-8-sig")))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print("MT5_TICK_READINESS_GATE status=" + audit["status"] +
          " reasons=" + ",".join(audit["reasons"]), flush=True)
    if a.require_ready and audit["status"] != "ready":
        raise SystemExit("Performance promotion blocked: tick/news/costs/holdout evidence missing")

if __name__ == "__main__":
    main()
