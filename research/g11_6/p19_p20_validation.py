"""P19/P20 phase gates.

Training 2023-01..2025-04. Independent validation 2025-05..2026-01
is ONLY accessible after immutable, explicitly approved strategy freeze;
Feb-Nov 2026 untouched holdout is not included in any file selection.
"""
import hashlib,json
from pathlib import Path
import pandas as pd

TRAIN_BEGIN=pd.Timestamp("2023-01-01",tz="UTC")
TRAIN_END=pd.Timestamp("2025-05-01",tz="UTC")
VALID_END=pd.Timestamp("2026-02-01",tz="UTC")
HOLDOUT_BEGIN=VALID_END
FOLDS=(("2023-01-01","2024-01-01","2024-05-01"),
       ("2023-01-01","2024-05-01","2024-09-01"),
       ("2023-01-01","2024-09-01","2025-01-01"),
       ("2023-01-01","2025-01-01","2025-05-01"))
MONTHS=tuple(f"{y}-{m:02}" for y in (2023,2024,2025)
             for m in range(1,13) if (y<2025 or m<=4))

def training_coverage(manifests):
    """Fail closed on missing months; calendar months != proof of tick continuity."""
    found={}
    for x in manifests:
        m=x.get("month")
        if m not in MONTHS or m in found or x.get("training_only") is not True:
            raise ValueError("duplicate, unapproved or nontraining tick month")
        if x.get("ticks",0)<=0 or len(x.get("raw_sha256",""))!=64:
            raise ValueError("invalid tick shard provenance")
        found[m]=x
    missing=[m for m in MONTHS if m not in found]
    return {"expected_months":len(MONTHS),"verified_months":len(found),
        "missing_months":missing,"complete_manifest_set":not missing,
        "full_tick_continuity_audited":False,
        "ready_for_walk_forward":False,
        "warning":"Monthly manifests alone cannot establish broker calendar coverage or absence of market-hour gaps."}

def fold_boundaries():
    folds=[]
    for a,b,c in FOLDS:
        x,y,z=(pd.Timestamp(s,tz="UTC") for s in (a,b,c))
        if not TRAIN_BEGIN<=x<y<z<=TRAIN_END:raise ValueError("fold leaks training")
        folds.append({"train_start":a,"selection_cutoff":b,"test_end_exclusive":c,
                      "selected_candidate":None,"abstained":True})
    return folds

def frozen_candidate(config,training_report,parity_report,coverage_report,
                     independent_training_wf_report):
    """Require strict pre-registration before P20 independent validation access."""
    blockers=[]
    if config.get("strategy") not in ("renko_tick","ichimoku_tk","heikin_ashi_flip","candlestick_engulfing"):
        blockers.append("unrecognized_strategy")
    if training_report.get("training_only") is not True:
        blockers.append("training_evidence_missing")
    if training_report.get("approved") is not True:
        blockers.append("training_risk_gate_not_passed")
    if parity_report.get("passed") is not True:
        blockers.append("mql_event_parity_unverified")
    if coverage_report.get("ready_for_walk_forward") is not True:
        blockers.append("continuous_tick_coverage_unverified")
    if independent_training_wf_report.get("training_only") is not True or independent_training_wf_report.get("passed") is not True:
        blockers.append("training_walk_forward_unverified")
    # Prevent inventing a permission bypass by passing fields from one-day diagnostics.
    approved=not blockers
    manifest={"schema":1,"independent_validation_permitted":approved,
        "untouched_holdout_permitted":False,"blockers":blockers,
        "candidate_sha256":hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest(),
        "frozen_config":config if approved else None,
        "source_code_commit_pin_required":True,
        "training_data_hash_pin_required":True}
    if approved:
        # Source/data attestations must be independently supplied, not derived from code.
        manifest["independent_validation_permitted"]=False
        manifest["blockers"].append("manual_frozen_commit_and_training_hash_attestation_required")
    return manifest

def validate_requested_period(start,end,freeze):
    start=pd.Timestamp(start);end=pd.Timestamp(end)
    if start.tz is None or end.tz is None:raise ValueError("UTC timezone required")
    if not TRAIN_END<=start<end<=VALID_END:
        raise ValueError("validation only; holdout or training period blocked")
    if freeze.get("independent_validation_permitted") is not True:
        raise ValueError("P20 FAIL CLOSED: no certified frozen strategy")
    raise ValueError("P20 deployment disabled pending audited frozen commit approval")

def write_status(path,coverage):
    result={"phase":"P19_P20","training_only":True,
        "walk_forward":fold_boundaries(),"coverage":coverage,
        "validation_evaluated":False,"holdout_evaluated":False,
        "independent_validation_permitted":False,
        "strategy_approved":False,"orders_permitted":False}
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    Path(path).write_text(json.dumps(result,indent=2)+"\n")
    return result
