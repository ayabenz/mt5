#!/usr/bin/env python3
"""No-model-secret publisher: commits ONLY a guarded strategy experiment report."""
import hashlib
import json
import os
import subprocess
from pathlib import Path
from strategy_lab import candidate_id,validate,MAX_EXPERIMENTS
from research_manager import directory,audit,permitted_entries
from trade_diagnosis import check_diagnosis

REPO="repos/ayabenz/mt5"

def api(method,path,data=None):
    cmd=["gh","api","--method",method,path]
    if data is not None:cmd.extend(["--input","-"])
    raw=subprocess.check_output(cmd,input=json.dumps(data).encode() if data is not None else None,timeout=45)
    return json.loads(raw) if raw else {}

def check(plan,report):
    if type(plan.get("generation")) is not int or plan["generation"]<2:
        raise ValueError("Generation missing or invalid")
    if plan["candidate"].get("entry") not in permitted_entries(plan["generation"]):
        raise ValueError("Campaign entry grammar forbidden")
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
    check_diagnosis(report)
    shadow=report.get("low_risk_diagnostic")
    if (type(shadow) is not dict or shadow.get("schema_version")!=1
        or shadow.get("shadow_only") is not True
        or shadow.get("training_only") is not True
        or shadow.get("not_for_strategy_promotion") is not True
        or shadow.get("non_executable_fractional_lots") is not True
        or shadow.get("risk_per_trade_pct")!=0.1
        or shadow.get("drawdown_limits_enforced") is not False
        or shadow.get("same_frozen_signals") is not True
        or shadow.get("same_execution_costs") is not True
        or shadow.get("observed_start")!="2023-01-01"
        or shadow.get("observed_end_exclusive")!="2025-05-01"):
        raise ValueError("Missing or unsafe shadow diagnostic provenance")
    sh_result=shadow.get("result",{})
    if (sh_result.get("diagnostic_only") is not True
        or sh_result.get("shadow_fractional_lots") is not True
        or sh_result.get("risk_per_trade_pct")!=0.1
        or sh_result.get("drawdown_limits_enforced") is not False
        or sh_result.get("valid_for_ea_promotion") is not False
        or sh_result.get("evaluated_to_end_of_input") is not True
        or sh_result.get("halted_by_total_dd") is not False):
        raise ValueError("Shadow experiment not isolated from tradable model")
    shadow_diag=shadow.get("diagnosis")
    if (not isinstance(shadow_diag,dict) or
        shadow_diag.get("trade_count")!=sh_result.get("trades") or
        shadow_diag.get("training_only") is not True or
        shadow_diag.get("cannot_establish_causality") is not True):
        raise ValueError("Shadow trade diagnosis inconsistent")
    stress=report.get("execution_cost_stress")
    if (not isinstance(stress,dict) or
        stress.get("commission_usd_per_lot_side")!=7.0 or
        stress.get("slippage_usd_per_oz")!=.10 or
        stress.get("same_frozen_signals") is not True or
        stress.get("training_only") is not True or
        not isinstance(stress.get("result"),dict)):
        raise ValueError("Execution cost stress evidence missing")
    if plan["experiment_budget"]!=MAX_EXPERIMENTS or not 1<=plan["experiment_sequence"]<=MAX_EXPERIMENTS:
        raise ValueError("Experiment budget exceeded")
    if report["technical_only_no_historical_news"] is not True or report["no_mt5_tick_parity"] is not True:
        raise ValueError("Required research limitations missing")
    return {"schema_version":1,"candidate":report["candidate"],
       "candidate_id":report["candidate_id"],"hypothesis":plan["hypothesis"],
       "diagnostic_reason":plan.get("diagnostic_reason"),
       "replay_memory_source_run_id":plan.get("replay_memory_source_run_id"),
       "replay_memory_digest":plan.get("replay_memory_digest"),
       "origin":plan["origin"],"experiment_sequence":plan["experiment_sequence"],
       "experiment_budget":MAX_EXPERIMENTS,"generation":plan["generation"],
       "campaign_started_at_utc":plan.get("campaign_started_at_utc"),
       "research_references":plan.get("research_references",[]),
       "training_only":True,
       "strategy_approved":False,"training_start":"2023-01-01",
       "training_end_exclusive":"2025-05-01",
       "risk_policy":report["risk_policy"],
       "data_sha256":report["data_sha256"],
       "diagnosis":report["diagnosis"],
       "low_risk_diagnostic":report["low_risk_diagnostic"],
       "execution_cost_stress":report["execution_cost_stress"],
       "baseline":report["baseline"],"candidate_result":report["candidate_result"],
       "independent_training_years":report["independent_training_years"],
       "limitations":report["research_note"]}

def main():
    plan=json.loads(Path("proposal/plan.json").read_text())
    report=json.loads(Path("results/report.json").read_text())
    record=check(plan,report)
    generation=record["generation"]
    target=directory(generation)+"/experiment_"+record["candidate_id"]+".json"
    for attempt in range(4):
        sha=api("GET",REPO+"/git/ref/heads/ea-ci")["object"]["sha"]
        base_tree=api("GET",REPO+"/git/commits/"+sha)["tree"]["sha"]
        tree=api("GET",REPO+"/git/trees/"+base_tree+"?recursive=1")
        if tree.get("truncated"):raise ValueError("GitHub tree incomplete")
        paths={x["path"] for x in tree["tree"] if x.get("type")=="blob"}
        if target in paths:
            print("Candidate already published; no changes")
            return
        campaign_files=[p for p in paths if p.startswith(directory(generation)+"/experiment_")]
        if len(campaign_files)>=MAX_EXPERIMENTS:
            raise ValueError("Campaign budget exhausted")
        if len(campaign_files)!=record["experiment_sequence"]-1:
            raise ValueError("Nonsequential publisher; retry with fresh evidence")
        prior_prefix=directory(generation-1)+"/experiment_"
        prior_files=sorted(p for p in paths if p.startswith(prior_prefix) and p.endswith(".json"))
        if len(prior_files)!=MAX_EXPERIMENTS:
            raise ValueError("Previous campaign incomplete")
        previous=[]
        import base64
        for previous_path in prior_files:
            doc=api("GET",REPO+"/contents/"+previous_path+"?ref=ea-ci")
            if doc.get("encoding")!="base64":raise ValueError("Previous provenance unavailable")
            previous.append(json.loads(base64.b64decode(doc["content"])))
        expected_audit=audit(generation-1,previous)
        if plan.get("previous_generation_audit")!=expected_audit:
            raise ValueError("Planner audit differs from independently recomputed history")
        if generation==2 and len(campaign_files)==0 and record["candidate"]["entry"] not in ("trend_retest","channel_breakout_6"):
            raise ValueError("First redesign must be structurally new")
        all_candidates={path.split("experiment_")[-1][:-5] for path in paths if "/experiment_" in path and path.endswith(".json")}
        if record["candidate_id"] in all_candidates:
            raise ValueError("Duplicate candidate across generations")
        if record["experiment_sequence"]==1 and not record.get("campaign_started_at_utc"):
            raise ValueError("New campaign has no start timestamp")
        if record["experiment_sequence"]>1 and record.get("campaign_started_at_utc") is not None:
            raise ValueError("Campaign start timestamp only belongs to first experiment")
        entries=[{"path":target,"mode":"100644","type":"blob",
                  "content":json.dumps(record,sort_keys=True,allow_nan=False,indent=2)+"\n"}]
        audit_path="research/strategy_campaigns/audits/generation_%03d.json"%(generation-1)
        if audit_path not in paths:
            entries.append({"path":audit_path,"mode":"100644","type":"blob",
                            "content":json.dumps(expected_audit,sort_keys=True,allow_nan=False,indent=2)+"\n"})
        newtree=api("POST",REPO+"/git/trees",{"base_tree":base_tree,"tree":entries})
        commit=api("POST",REPO+"/git/commits",{"tree":newtree["sha"],"parents":[sha],
            "message":"research(ai): generation %d experiment %d (%s)"%(generation,record["experiment_sequence"],record["candidate_id"])})
        try:
            api("PATCH",REPO+"/git/refs/heads/ea-ci",{"sha":commit["sha"],"force":False})
        except subprocess.CalledProcessError:
            # When another approved commit advances ea-ci, discard this detached
            # commit, re-read branch head, and reconstruct/verify against latest.
            current=api("GET",REPO+"/git/ref/heads/ea-ci")["object"]["sha"]
            if current==sha:
                raise
            print("Publish raced with another ea-ci commit; revalidating",attempt+1)
            continue
        break
    else:
        raise RuntimeError("Publisher could not rebase on current branch after 4 attempts")

    print("Generation experiment and audit committed:",commit["sha"])
    # Candidate training qualification is advisory; validation never optimizes on OOS.
    from strategy_validation import training_gate
    if training_gate(report["candidate_result"]):
        api("POST",REPO+"/actions/workflows/ai-strategy-validation.yml/dispatches",
            {"ref":"ea-ci","inputs":{"generation":str(generation),
                                  "candidate_id":record["candidate_id"]}})
        print("FROZEN_CHRONOLOGICAL_VALIDATION_DISPATCHED",record["candidate_id"])
    if record["experiment_sequence"]<MAX_EXPERIMENTS:
        api("POST",REPO+"/actions/workflows/ai-strategy-lab.yml/dispatches",
            {"ref":"ea-ci","inputs":{"continue_research":"true"}})
        print("Next generation experiment dispatched")
    else:
        # This run is still active; the separate hourly watchdog can recover a
        # missed dispatch after the current run completes. Duplicate launches
        # are prevented by the Strategy Lab concurrency group and history gates.
        api("POST",REPO+"/actions/workflows/ai-strategy-lab.yml/dispatches",
            {"ref":"ea-ci","inputs":{"continue_research":"true"}})
        print("Campaign complete: immediately dispatched audited next generation")

if __name__=="__main__":
    main()
