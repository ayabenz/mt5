#!/usr/bin/env python3
"""P4 evidence audit: compare original M1 reference against real tick pilot.

A one-day control EA comparison CANNOT validate performance. No 2026 holdout.
"""
import argparse,json
from pathlib import Path

def get(file):
    return json.loads(file.read_text(encoding="utf-8-sig")) if file and file.exists() else None
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--p0",type=Path,required=False)
    p.add_argument("--p1-import",type=Path,required=False)
    p.add_argument("--p1-tester",type=Path,required=False)
    p.add_argument("--p2",type=Path,required=False)
    p.add_argument("--risk-dir",type=Path,required=False)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    p0=get(a.p0);imp=get(a.p1_import);test=get(a.p1_tester);cost=get(a.p2)
    risks=[]
    for year in (2023,2024,2025,2026):
        f=a.risk_dir/f"risk-lock-{year}.json" if a.risk_dir else None
        x=get(f)
        if x is not None:risks.append(x)
    real_verified=(
        bool(p0) and bool(imp) and bool(test) and
        p0.get("observed_quote_provenance") is True and
        imp.get("status")=="verified_native_custom_symbol_tick_readback" and
        p0.get("tick_count")==imp.get("native_copyticksrange_count") and
        test.get("tester_real_tick_model_requested_and_report_nonzero") is True)
    baseline=next((x for x in (test or {}).get("run_types",[]) if x.get("model")==1),None)
    real=next((x for x in (test or {}).get("run_types",[]) if x.get("model")==4),None)
    safeguards={
       "training_pilot_2024_03_05_only":True,
       "real_tick_import_and_test_proven":real_verified,
       "one_day_observed_quote_count":p0.get("tick_count") if p0 else None,
       "real_tick_model_tested_ticks":real.get("processed_tester_ticks") if real else None,
       "m1_ohlc_model_tested_ticks":baseline.get("processed_tester_ticks") if baseline else None,
       "real_tick_vs_generated_tick_count_comparable": bool(baseline and real),
       "execution_cost_stress_reported":bool(cost and cost.get("status")=="complete"),
       "daily_vs_total_lock_reports":len(risks),
       "full_month_observed_tick_coverage_proven":False,
       "trading_strategy_real_tick_profit_comparison_proven":False,
       "independent_untouched_holdout":False,
       "historical_high_impact_usd_news_coverage_proven":False,
       "broker_fees_and_slippage_independently_verified":False,
    }
    required_fail=[k for k in (
        "full_month_observed_tick_coverage_proven",
        "trading_strategy_real_tick_profit_comparison_proven",
        "independent_untouched_holdout",
        "historical_high_impact_usd_news_coverage_proven",
        "broker_fees_and_slippage_independently_verified") if not safeguards[k]]
    report={"schema_version":1,"status":"research_ready" if real_verified else "tick_import_or_tester_unverified",
        "performance_validation_status":"blocked",
        "promotion_to_live_trading":False,
        "source_timeframe":"2024-03-05 UTC pilot, previously inspected training",
        "source_workflow":"dukascopy-real-tick-pilot.yml",
        "source_reference_annual_usd":"run 52273203231, M1 OHLC History Quality 0%",
        "source_tick_vs_mt5_tester":safeguards,
        "risk_events_by_year":[{"year":r["year"],"lock_summary":r.get("lock_summary")}
                               for r in sorted(risks,key=lambda x:x["year"])],
        "p2_cost_scenarios":cost.get("scenario_rows") if cost else None,
        "blocked_independent_validation_reasons":required_fail}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(f"P4_VALIDATION_GATE evidence_tick={int(real_verified)} risk_years={len(risks)} cost={int(bool(cost))} trading_promotion=blocked")
if __name__=="__main__":main()
