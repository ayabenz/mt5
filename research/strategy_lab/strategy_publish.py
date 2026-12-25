#!/usr/bin/env python3
"""No-model-secret publisher: commits ONLY a guarded strategy experiment report."""
import hashlib
import json
import os
import subprocess
from pathlib import Path
from strategy_lab import candidate_id,validate,MAX_EXPERIMENTS

REPO="repos/ayabenz/mt5"

def api(method,path,data=None):
    cmd=["gh","api","--method",method,path]
    if data is not None:cmd.extend(["--input","-"])
    raw=subprocess.check_output(cmd,input=json.dumps(data).encode() if data is not None else None,timeout=45)
    return json.loads(raw) if raw else {}

def check(plan,report):
    if plan["candidate_id"]!=candidate_id(validate(plan["candidate"])):
        raise ValueError("Candidate plan integrity failure")
    if report["candidate_id"]!=plan["candidate_id"] or report["candidate"]!=validate(plan["candidate"]):
        raise ValueError("Executed strategy differs from proposed candidate")
    if (report["training_only"] is not True or report["validation_evaluated"] is not False
        or report["holdout_evaluated"] is not False or
        report["strategy_approved"] is not False or
        report["risk_parameters_modified"] is not False):
        raise ValueError("Training and risk gates failed")
    if report.get("risk_policy")!={"risk_per_trade_pct":2.0,"daily_dd_pct":5.0,"max_total_dd_pct":10.0}:
        raise ValueError("Wrong risk campaign")
    if report["training_start"]!="2023-01-01" or report["training_end_exclusive"]!="2025-05-01":
        raise ValueError("Unexpected training split")
    if set(report["data_sha256"])!={"2023.parquet","2024.parquet","2025.parquet"}:
        raise ValueError("Missing data provenance")
    if report["training_m1_bars"]<500000 or set(report["independent_training_years"])!={"2023","2024","2025"}:
        raise ValueError("Inadequate training evidence")
    if plan["experiment_budget"]!=MAX_EXPERIMENTS or not 1<=plan["experiment_sequence"]<=MAX_EXPERIMENTS:
        raise ValueError("Experiment budget exceeded")
    if report["technical_only_no_historical_news"] is not True or report["no_mt5_tick_parity"] is not True:
        raise ValueError("Required research limitations missing")
    return {"schema_version":1,"candidate":report["candidate"],
       "candidate_id":report["candidate_id"],"hypothesis":plan["hypothesis"],
       "origin":plan["origin"],"experiment_sequence":plan["experiment_sequence"],
       "experiment_budget":MAX_EXPERIMENTS,"training_only":True,
       "strategy_approved":False,"training_start":"2023-01-01",
       "training_end_exclusive":"2025-05-01",
       "risk_policy":report["risk_policy"],
       "data_sha256":report["data_sha256"],
       "baseline":report["baseline"],"candidate_result":report["candidate_result"],
       "independent_training_years":report["independent_training_years"],
       "limitations":report["research_note"]}

def main():
    plan=json.loads(Path("proposal/plan.json").read_text())
    report=json.loads(Path("results/report.json").read_text())
    record=check(plan,report)
    target="research/strategy_experiments_risk2_dailydd5/experiment_"+record["candidate_id"]+".json"
    sha=api("GET",REPO+"/git/ref/heads/ea-ci")["object"]["sha"]
    base_tree=api("GET",REPO+"/git/commits/"+sha)["tree"]["sha"]
    tree=api("GET",REPO+"/git/trees/"+base_tree+"?recursive=1")
    if tree.get("truncated"):raise ValueError("GitHub tree incomplete")
    paths={x["path"] for x in tree["tree"]}
    if target in paths:
        print("Candidate already published; no changes")
        return
    if len([p for p in paths if p.startswith("research/strategy_experiments_risk2_dailydd5/experiment_")])>=MAX_EXPERIMENTS:
        raise ValueError("Experiment budget already used")
    content=json.dumps(record,sort_keys=True,allow_nan=False,indent=2)+"\n"
    newtree=api("POST",REPO+"/git/trees",{"base_tree":base_tree,
        "tree":[{"path":target,"mode":"100644","type":"blob","content":content}]})
    commit=api("POST",REPO+"/git/commits",{"tree":newtree["sha"],"parents":[sha],
        "message":"research(ai): train-only strategy hypothesis "+record["candidate_id"]})
    api("PATCH",REPO+"/git/refs/heads/ea-ci",{"sha":commit["sha"],"force":False})
    print("AI strategy experiment committed:",commit["sha"])
    if record["experiment_sequence"]<MAX_EXPERIMENTS:
        api("POST",REPO+"/actions/workflows/ai-strategy-lab.yml/dispatches",
            {"ref":"ea-ci","inputs":{"continue_research":"true"}})
        print("Next bounded experiment dispatched")
    else:print("Experiment budget reached: autonomous loop paused safely")

if __name__=="__main__":
    main()
