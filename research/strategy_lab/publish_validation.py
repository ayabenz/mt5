"""Publish a frozen, independent validation report as JSON only.

The validation dataset never updates a candidate's parameters or training result.
"""
import base64
import json
import subprocess
from pathlib import Path
from strategy_lab import candidate_id
from strategy_validation import verify_frozen,RISK
from trade_diagnosis import check_diagnosis

REPO="repos/ayabenz/mt5"

def api(method,path,data=None):
    cmd=["gh","api","--method",method,path]
    if data is not None:cmd+=["--input","-"]
    raw=subprocess.check_output(cmd,input=json.dumps(data).encode() if data is not None else None,timeout=45)
    return json.loads(raw) if raw else {}

def check(source,report):
    candidate=verify_frozen(source)
    if (report.get("candidate_id")!=candidate_id(candidate)
        or report.get("candidate")!=candidate
        or report.get("risk_policy")!=RISK
        or report.get("validation_only") is not True
        or report.get("holdout_evaluated") is not False
        or report.get("used_for_parameter_selection") is not False
        or report.get("strategy_approved") is not False
        or report.get("start")!="2025-05-01"
        or report.get("end_exclusive")!="2026-02-01"
        or set(report.get("data_sha256",{}))!={"2025.parquet","2026.parquet"}):
        raise ValueError("Validation report failed immutable independent checks")
    check_diagnosis({"diagnosis":report.get("diagnosis"),"candidate_result":report.get("result")})
    return {"schema_version":1,"generation":source["generation"],
            "candidate_id":candidate_id(candidate),"frozen_candidate":candidate,
            "training_candidate_pf":source["candidate_result"]["profit_factor"],
            "validation":report,"strategy_approved":False,
            "holdout_evaluated":False,"validation_not_used_for_optimization":True}

def main():
    source=json.loads(Path("frozen/selected-candidate.json").read_text())
    report=json.loads(Path("validation/report.json").read_text())
    doc=check(source,report)
    target="research/strategy_validations/generation_%03d/candidate_%s.json"%(
        doc["generation"],doc["candidate_id"])
    sha=api("GET",REPO+"/git/ref/heads/ea-ci")["object"]["sha"]
    tree_sha=api("GET",REPO+"/git/commits/"+sha)["tree"]["sha"]
    tree=api("GET",REPO+"/git/trees/"+tree_sha+"?recursive=1")
    if tree.get("truncated"):raise ValueError("Repository tree truncated")
    if target in {x["path"] for x in tree["tree"]}:
        print("VALIDATION_ALREADY_PUBLISHED")
        return
    newtree=api("POST",REPO+"/git/trees",{"base_tree":tree_sha,
        "tree":[{"path":target,"mode":"100644","type":"blob",
            "content":json.dumps(doc,sort_keys=True,allow_nan=False,indent=2)+"\n"}]})
    commit=api("POST",REPO+"/git/commits",{"tree":newtree["sha"],"parents":[sha],
        "message":"research(validation): frozen independent candidate "+doc["candidate_id"]})
    api("PATCH",REPO+"/git/refs/heads/ea-ci",{"sha":commit["sha"],"force":False})
    print("VALIDATION_RECORDED",commit["sha"])

if __name__=="__main__":
    main()
