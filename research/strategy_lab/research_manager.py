"""Audited generational research: immutable campaigns, no holdout, no overfitting promotions."""
import json
import re
from collections import Counter
from datetime import datetime,timezone

LEGACY="research/strategy_experiments_risk2_dailydd5"
NEW_ROOT="research/strategy_campaigns"
BUDGET=12
REQUIRED_RISK={"risk_per_trade_pct":2.0,"daily_dd_pct":5.0,"max_total_dd_pct":10.0}
ENTRY_BY_GENERATION={
    2:("trend_retest","channel_breakout_6"),
    3:("channel_breakout_12","trend_impulse"),
}
MAX_CAMPAIGNS_PER_UTC_DAY=1

def directory(gen):
    if type(gen) is not int or gen<1:return None
    return LEGACY if gen==1 else NEW_ROOT+"/generation_%03d"%gen

def audit(generation,records):
    if len(records)!=BUDGET or set(r["experiment_sequence"] for r in records)!=set(range(1,BUDGET+1)):
        raise ValueError("Campaign needs 12 uniquely sequenced results")
    if any(r.get("training_only") is not True or r.get("strategy_approved") is not False
           or r.get("risk_policy")!=REQUIRED_RISK for r in records):
        raise ValueError("Unverified research provenance")
    valid=[r for r in records if isinstance(r.get("candidate_result"),dict)]
    if len(valid)!=BUDGET:raise ValueError("Missing candidate metrics")
    pf=[r["candidate_result"].get("profit_factor") for r in valid]
    qualified=[r for r in valid if r["candidate_result"].get("profit_factor") is not None
        and r["candidate_result"]["profit_factor"]>=1.5
        and r["candidate_result"].get("trades",0)>=300
        and r["candidate_result"].get("max_equity_drawdown_estimate",1)>0
        and r["candidate_result"]["max_equity_drawdown_estimate"]<=.1
        and r["candidate_result"].get("net_closed_pnl_idr",0)>0
        and r["candidate_result"].get("halted_by_total_dd") is False]
    best=max(valid,key=lambda r:r["candidate_result"].get("profit_factor") or -1)
    return {"generation":generation,"count":BUDGET,"training_only":True,
            "validation_evaluated":False,"holdout_evaluated":False,
            "strategy_approved":False,"risk_policy":REQUIRED_RISK,
            "best_candidate_id":best["candidate_id"],
            "best_pf":best["candidate_result"].get("profit_factor"),
            "best_trades":best["candidate_result"].get("trades"),
            "passed_training_gate_count":len(qualified),
            "root_cause":"negative_training_expectancy_or_insufficient_independent_evidence"
                if not qualified else "training_candidates_require_independent_validation",
            "next_action":"structurally_new_closed_candle_hypothesis"
                if not qualified else "freeze_candidates_and_request_independent_validation",
            "never_claim_profit":True}

def can_start_campaign(known,now,limit=MAX_CAMPAIGNS_PER_UTC_DAY):
    """Known list holds UTC start timestamps for newly opened campaigns."""
    if now.tzinfo is None:raise ValueError("UTC aware timestamp required")
    today=now.astimezone(timezone.utc).date()
    return sum(datetime.fromisoformat(x.replace("Z","+00:00")).astimezone(timezone.utc).date()==today
               for x in known)<limit

def permitted_entries(g):
    # Explicitly frozen research grammars. No model-generated code allowed.
    return ENTRY_BY_GENERATION.get(g,("trend_retest","channel_breakout_6","channel_breakout_12","trend_impulse"))

def safe_gate_result(a):
    return a["passed_training_gate_count"]>0
