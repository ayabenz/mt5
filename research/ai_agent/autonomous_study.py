"""Autonomous training-only developer/analyst: one bounded, auditable study per run.

The model proposes a hypothesis in prose. Selection can only choose an immutable
study ID; neither model prose nor training files become executable code.
"""
import hashlib
import json
import math
import os
import re
from pathlib import Path

CATALOG=("realized_payoff","yearly_robustness","execution_cost_stress")
NAMES={
    "realized_payoff":"Observed stop/take payoff and realized R",
    "yearly_robustness":"Independent training-year consistency",
    "execution_cost_stress":"Additional adverse-cost stress (no refills or price-path inference)"
}
SOURCE="training-four-arm-audit-v3.json"

def stable_id(source_run, study):
    if type(source_run) is not int or source_run<=0 or study not in CATALOG:
        raise ValueError("Invalid source/study")
    return hashlib.sha256((str(source_run)+":"+study).encode()).hexdigest()[:20]

def choose(source_run, existing, decision):
    """Prefer model's supported hypothesis, otherwise deterministic bounded queue."""
    pending=[x for x in CATALOG if stable_id(source_run,x) not in existing]
    if not pending: return None
    hint=(decision or {}).get("next_test","")
    if not isinstance(hint,str): hint=""
    lookup={
        "realized_payoff":r"stop|take|payoff|win rate|r.multiple|expectancy",
        "yearly_robustness":r"year|annual|2023|2024|2025|stability|regime",
        "execution_cost_stress":r"spread|slippage|commission|cost|bid/ask",
    }
    matching=[p for p in pending if re.search(lookup[p],hint,re.I)]
    return matching[0] if matching else pending[0]

def finite(v):
    return type(v) in (int,float) and math.isfinite(v)

def summarize(report,study):
    if report.get("training_only_no_validation_evaluated") is not True or report.get("holdout_untouched") is not True:
        raise ValueError("Training/holdout boundary not verified")
    if report.get("training_start")!="2023-01-01" or report.get("training_end_exclusive")!="2025-05-01":
        raise ValueError("Training interval changed")
    arms=report.get("arms") or {}
    if set(arms)!={"baseline","relative_volume_ge_1p2","body_strength_ge_0p50","both_filters"}:
        raise ValueError("Unexpected frozen arms")
    if study=="realized_payoff":
        result={}
        for name,arm in arms.items():
            trades=arm.get("trade_ledger",[])
            if len(trades)!=arm.get("trades"): raise ValueError("Ledger/count mismatch")
            rv=[t.get("realized_r_multiple") for t in trades]
            if not rv or not all(finite(x) for x in rv): raise ValueError("Missing realized risk multiples")
            wins=[t for t in trades if t["pnl_idr"]>0]
            losses=[t for t in trades if t["pnl_idr"]<0]
            if not wins or not losses: raise ValueError("Insufficient win/loss evidence")
            mw=math.fsum(t["pnl_idr"] for t in wins)/len(wins)
            ml=math.fsum(t["pnl_idr"] for t in losses)/len(losses)
            break_even=abs(ml)/(mw+abs(ml))
            result[name]={"trades":len(trades),"win_fraction":round(len(wins)/len(trades),8),
                          "break_even_win_fraction":round(break_even,8),
                          "win_rate_gap":round(len(wins)/len(trades)-break_even,8),
                          "mean_realized_r":round(math.fsum(rv)/len(rv),8),
                          "stop_count":sum(t["reason"]=="stop" for t in trades),
                          "take_count":sum(t["reason"]=="take" for t in trades)}
        return result
    if study=="yearly_robustness":
        result={}
        for name,arm in arms.items():
            annual=arm.get("isolated_years") or {}
            if set(annual)!={"2023","2024","2025"}: raise ValueError("Missing independent year audit")
            result[name]={}
            for year,row in annual.items():
                if row.get("status")!="independent_training_diagnostic":
                    raise ValueError("Unexpected year state")
                result[name][year]={k:row.get(k) for k in
                    ("trades","net_closed_pnl_idr","profit_factor",
                     "max_equity_drawdown_estimate","halted_by_total_dd","mean_realized_r_multiple")}
        return result
    if study=="execution_cost_stress":
        # Additional *adverse* USD/lot/side commissions only, without rerunning
        # the price path. Do not present as a full counterfactual backtest.
        scenario=report.get("cost_scenario") or {}
        fx=scenario.get("fixed_usdidr")
        if not finite(fx) or fx<=0: raise ValueError("Missing cost conversion")
        result={}
        for name,arm in arms.items():
            ledger=arm.get("trade_ledger",[])
            if len(ledger)!=arm.get("trades"): raise ValueError("Ledger/count mismatch")
            gross=arm.get("net_closed_pnl_idr")
            if not finite(gross): raise ValueError("Missing net profit")
            lots=[t.get("lot") for t in ledger]
            if not all(finite(v) and v>0 for v in lots): raise ValueError("Invalid lot")
            # One additional dollar per lot per side (two sides), always worse.
            extra=math.fsum(2*v*fx for v in lots)
            result[name]={"observed_net_pnl_idr":gross,
                          "stress_extra_commission_usd_per_lot_per_side":1.,
                          "stress_extra_commission_idr":round(extra,2),
                          "cost_stressed_net_pnl_idr":round(gross-extra,2)}
        return result
    raise ValueError("Unregistered study")

def result_document(source_run,study,report):
    return {
        "schema_version":1,"study_id":stable_id(source_run,study),
        "source_run_id":source_run,"study":study,"hypothesis":NAMES[study],
        "training_only":True,"validation_evaluated":False,
        "holdout_evaluated":False,"strategy_approved":False,
        "simulation_changed":False,"risk_limits_unchanged":True,
        "interpretation":"Descriptive training-only, not a new strategy, no parameter tuning or MT5 tick parity.",
        "results":summarize(report,study)}

def main():
    input_path=Path("agent-input")/SOURCE
    metadata=json.loads(Path("agent-output/evidence.json").read_text())
    runs=[r for r in metadata.get("runs",[]) if r["workflow"]=="dukascopy-v3-training.yml" and r["conclusion"]=="success"]
    if not runs or not input_path.exists():
        print("No verified training artifact; no study")
        return
    source=max(r["id"] for r in runs)
    if input_path.stat().st_size>20_000_000: raise ValueError("Training report too large")
    report=json.loads(input_path.read_text())
    if not all(k in report for k in ("training_data_sha256","cost_scenario","arms")):
        raise ValueError("Missing provenance")
    existing_data=json.loads(Path("agent-output/study-index.json").read_text()) if Path("agent-output/study-index.json").exists() else {}
    existing=set(existing_data.get("existing",[]))
    decision_path=Path("agent-output/decision.json")
    decision=json.loads(decision_path.read_text()) if decision_path.exists() else {}
    selected=choose(source,existing,decision)
    if selected is None:
        print("All fixed studies completed for training run",source)
        return
    result=result_document(source,selected,report)
    digest=hashlib.sha256(json.dumps(result,sort_keys=True,allow_nan=False).encode()).hexdigest()
    result["result_sha256"]=digest
    out=Path("agent-output")
    out.mkdir(exist_ok=True)
    (out/"autonomous-study.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    print("Autonomous study executed:",selected,"source run:",source)

if __name__=="__main__":
    main()
