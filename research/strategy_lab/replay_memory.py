"""Load and validate immutable, training-only replay evidence as AI research memory.

This module does not score, select, promote or test a candidate. It only
supplies a bounded source-backed diagnosis to the next hypothesis generator.
"""
import base64
import json
import math
import re

MEMORY_PATH="research/strategy_memory/generation_005_shadow_diagnosis.json"
ALLOWED_FAMILIES={"volatility_squeeze_breakout","liquidity_sweep_reversal"}
RISK={"risk_per_trade_pct":2,"daily_dd_pct":5,"max_total_dd_pct":10}

def validate_memory(doc,known_candidate_ids):
    if not isinstance(doc,dict) or doc.get("schema_version")!=1 or doc.get("memory_type")!="completed_shadow_replay":
        raise ValueError("Missing or unsupported replay memory schema")
    if (doc.get("generation")!=5 or doc.get("source_run_id")!=51839290743
        or doc.get("source_artifact_id")!=17869900224
        or doc.get("source_artifact_digest")!="sha256:7cc94e409f9bb06d1a3335a04c3c1f9674862f9c301b74ae8df068ab16287643"
        or doc.get("pinned_evidence_ref")!="9c0b41d4c8861beea6d70e78d7c4d9845ec8baeadbc54b7c7a01e4d7d270e0c9"
        or doc.get("training_start")!="2023-01-01"
        or doc.get("training_end_exclusive")!="2025-05-01"
        or doc.get("risk_policy")!=RISK or doc.get("shadow_risk_pct")!=.1
        or doc.get("synthetic_fractional_lots") is not True
        or doc.get("drawdown_limits_enforced_in_shadow") is not False
        or doc.get("shadow_not_for_promotion") is not True
        or doc.get("holdout_evaluated") is not False
        or doc.get("independent_validation_evaluated") is not False
        or doc.get("historical_replay_mismatch_count")!=0
        or doc.get("campaign_candidate_count")!=12):
        raise ValueError("Shadow replay provenance or training boundary violation")
    rows=doc.get("per_candidate")
    if not isinstance(rows,list) or len(rows)!=12 or [r.get("sequence") for r in rows]!=list(range(1,13)):
        raise ValueError("Replay must cover twelve ordered candidates")
    ids=set()
    for row in rows:
        identity=row.get("candidate_id")
        if (not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{20}",identity)
            or identity in ids or identity not in known_candidate_ids
            or row.get("entry") not in ALLOWED_FAMILIES):
            raise ValueError("Missing or unexpected historical candidate")
        ids.add(identity)
        n=row.get("shadow_trades")
        buy=row.get("buy",{})
        sell=row.get("sell",{})
        if (type(n) is not int or n<=0 or type(row.get("primary_trades")) is not int
            or row["primary_trades"]<=0 or type(buy.get("trades")) is not int
            or type(sell.get("trades")) is not int or
            buy["trades"]+sell["trades"]!=n or
            row.get("stop",0)+row.get("take",0)!=n):
            raise ValueError("Replay trade accounting inconsistent")
        for key in ("shadow_profit_factor","shadow_avg_r"):
            x=row.get(key)
            if isinstance(x,bool) or type(x) not in (int,float) or not math.isfinite(x):
                raise ValueError("Invalid numeric replay outcome")
        if row["shadow_profit_factor"]>=1 or row["shadow_avg_r"]>=0:
            raise ValueError("Replay conclusions not supported by evidence")
        for group in (buy,sell):
            if type(group.get("avg_r")) not in (int,float) or not math.isfinite(group["avg_r"]):
                raise ValueError("Invalid directional evidence")
    if (doc.get("observed_trades_overlapping")!=sum(r["shadow_trades"] for r in rows)
        or doc.get("candidate_profit_factor_below_one_count")!=12
        or doc.get("candidate_negative_r_count")!=12):
        raise ValueError("Replay rollup mismatch")
    groups=doc.get("by_family",{})
    if set(groups)!=ALLOWED_FAMILIES:
        raise ValueError("Missing family evidence")
    for name in sorted(ALLOWED_FAMILIES):
        subset=[r for r in rows if r["entry"]==name]
        total=sum(r["shadow_trades"] for r in subset)
        weighted=sum(r["shadow_avg_r"]*r["shadow_trades"] for r in subset)/total
        group=groups[name]
        if (group.get("candidates")!=len(subset)
            or group.get("observed_trades_overlapping")!=total
            or group.get("no_profitable_candidate") is not True
            or abs(group.get("weighted_avg_r",float("inf"))-weighted)>1e-5):
            raise ValueError("Family replay aggregation mismatch")
    return {
        "source_run_id":doc["source_run_id"],"generation":5,
        "training_only":True,"shadow_not_for_promotion":True,
        "observations_are_correlated":True,
        "all_12_shadow_candidates_negative_r_and_pf_below_one":True,
        "observed_trades_overlapping":doc["observed_trades_overlapping"],
        "by_family":doc["by_family"],
        "per_candidate":rows,
        "interpretation_constraints":doc["interpretation_constraints"],
        "source_artifact_digest":doc["source_artifact_digest"]
    }

def load_memory(fetch,known_candidate_ids):
    # The caller must fetch the exact file from the ea-ci GitHub API at a
    # pinned branch/ref. No model-provided paths or URLs are accepted.
    response=fetch("repos/ayabenz/mt5/contents/"+MEMORY_PATH+"?ref=ea-ci")
    if not isinstance(response,dict) or response.get("encoding")!="base64":
        raise ValueError("Trusted diagnostic memory unavailable")
    data=json.loads(base64.b64decode(response["content"],validate=False))
    return validate_memory(data,set(known_candidate_ids))
