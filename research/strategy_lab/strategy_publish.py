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
from research_scorecard import scorecard

REPO="repos/ayabenz/mt5"

def api(method,path,data=None):
    cmd=["gh","api","--method",method,path]
    if data is not None:cmd.extend(["--input","-"])
    raw=subprocess.check_output(cmd,input=json.dumps(data).encode() if data is not None else None,timeout=45)
    return json.loads(raw) if raw else {}

def publish_json(path,value,message):
    """Create a JSON-only file using Github Contents API, no git tree/commit SHA."""
    import base64
    body=json.dumps(value,sort_keys=True,allow_nan=False,indent=2)+"\n"
    result=api("PUT",REPO+"/contents/"+path,{
        "branch":"ea-ci","message":message,
        "content":base64.b64encode(body.encode("utf-8")).decode("ascii")})
    if not isinstance(result,dict) or not result.get("commit",{}).get("sha"):
        raise ValueError("Contents API did not confirm a commit")
    return result["commit"]["sha"]

def refresh_dashboard_after_publish():
    """Best-effort UI refresh; must never invalidate an already-published result.

    Explicit workflow_dispatch is reliable for GITHUB_TOKEN-triggered research
    chains where workflow_run on the downstream workflow may not fire.
    Dashboard has a periodic backup if GitHub's dispatch is unavailable.
    """
    try:
        api("POST",REPO+"/actions/workflows/ai-agent-dashboard.yml/dispatches",
            {"ref":"main"})
        print("DASHBOARD_REFRESH_DISPATCHED",flush=True)
        return True
    except (subprocess.CalledProcessError,subprocess.TimeoutExpired) as exc:
        print("DASHBOARD_REFRESH_DEFERRED_TO_SCHEDULE",type(exc).__name__,flush=True)
        return False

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
    category=plan.get("provider_category","legacy")
    if category not in ("success","rate_limit","network","server","quota",
        "auth","invalid_response","other","not_configured","not_attempted",
        "existing_circuit_breaker","invalid_configuration","unknown","legacy",
        "duplicate_or_forbidden"):
        raise ValueError("Unrecognized model failure category")
    provider=plan.get("provider_name","legacy")
    if provider not in ("nvidia","quotum","legacy"):
        raise ValueError("Unknown provider provenance")
    return {"schema_version":1,
       "provider_name":provider,
       "provider_category":category,
       "proposed_at_utc":plan.get("proposed_at_utc"),
       "candidate":report["candidate"],
       "candidate_id":report["candidate_id"],"hypothesis":plan["hypothesis"],
       "research_evaluation":scorecard(report),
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
    # GitHub SHA-256 repositories may reject a freshly-created git tree
    # during POST /git/commits with HTTP 422 ("Tree SHA does not exist").
    # The Contents API is proven to work in this repository and performs
    # per-file, non-force, expected-SHA updates without detached tree objects.
    for attempt in range(4):
        tree=api("GET",REPO+"/git/trees/ea-ci?recursive=1")
        if tree.get("truncated"):
            raise ValueError("GitHub tree incomplete")
        paths={x["path"] for x in tree["tree"] if x.get("type")=="blob"}
        existing=target in paths
        if not existing:
            campaign_files=[p for p in paths if p.startswith(directory(generation)+"/experiment_")]
            if len(campaign_files)>=MAX_EXPERIMENTS:
                raise ValueError("Campaign budget exhausted")
            if len(campaign_files)!=record["experiment_sequence"]-1:
                raise ValueError("Nonsequential publisher; retry with fresh evidence")
        prior_prefix=directory(generation-1)+"/experiment_"
        prior_files=sorted(p for p in paths if p.startswith(prior_prefix) and p.endswith(".json"))
        if len(prior_files)!=MAX_EXPERIMENTS:
            raise ValueError("Previous campaign incomplete")
        import base64
        previous=[]
        for previous_path in prior_files:
            doc=api("GET",REPO+"/contents/"+previous_path+"?ref=ea-ci")
            if doc.get("encoding")!="base64":
                raise ValueError("Previous provenance unavailable")
            previous.append(json.loads(base64.b64decode(doc["content"])))
        expected_audit=audit(generation-1,previous)
        if plan.get("previous_generation_audit")!=expected_audit:
            raise ValueError("Planner audit differs from independently recomputed history")
        if generation==2 and not existing and len(campaign_files)==0 and record["candidate"]["entry"] not in ("trend_retest","channel_breakout_6"):
            raise ValueError("First redesign must be structurally new")
        if not existing:
            all_candidates={path.split("experiment_")[-1][:-5]
                for path in paths if "/experiment_" in path and path.endswith(".json")}
            if record["candidate_id"] in all_candidates:
                raise ValueError("Duplicate candidate across generations")
        if record["experiment_sequence"]==1 and not record.get("campaign_started_at_utc"):
            raise ValueError("New campaign has no start timestamp")
        if record["experiment_sequence"]>1 and record.get("campaign_started_at_utc") is not None:
            raise ValueError("Campaign start timestamp only belongs to first experiment")
        audit_path="research/strategy_campaigns/audits/generation_%03d.json"%(generation-1)
        try:
            if audit_path in paths:
                remote=api("GET",REPO+"/contents/"+audit_path+"?ref=ea-ci")
                if json.loads(base64.b64decode(remote["content"]))!=expected_audit:
                    raise ValueError("Historical audit mismatch")
            else:
                publish_json(audit_path,expected_audit,
                    "research(ai): verified generation %d audit"%(generation-1))
            if existing:
                remote=api("GET",REPO+"/contents/"+target+"?ref=ea-ci")
                if json.loads(base64.b64decode(remote["content"]))!=record:
                    raise ValueError("Conflicting candidate report already published")
                print("Candidate already published identically; resume dispatch")
            else:
                publish_json(target,record,
                    "research(ai): generation %d experiment %d (%s)"%(
                        generation,record["experiment_sequence"],record["candidate_id"]))
            break
        except subprocess.CalledProcessError:
            # Revalidate the entire campaign before a bounded retry. Never
            # force-push or overwrite different contents.
            if attempt==3:
                raise
            print("Publisher Content API conflict; retry",attempt+1,flush=True)
    else:
        raise RuntimeError("Publisher did not finish after bounded retries")
    print("Generation experiment and audit committed via Contents API:",target)
    refresh_dashboard_after_publish()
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
