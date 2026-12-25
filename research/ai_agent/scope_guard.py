"""Deterministic scope control. No model prose can authorize a new action."""
import re

def agenda(evidence):
    current=[r["run_id"] for r in evidence.get("failure_diagnostics",[]) if not r["superseded"]]
    if current:
        return {"kind":"diagnose_ci_failure","eligible_run_ids":current}
    return {"kind":"review_historical_diagnostics","eligible_run_ids":[]}

def validate_scope(decision,evidence):
    plan=agenda(evidence)
    if decision["action"]=="retry_failed" and decision["run_id"] not in plan["eligible_run_ids"]:
        return False,"retry_not_in_current_agenda"
    # Text is advisory only. Catch repeated configuration proposals when ready.
    next_test=decision["next_test"]
    if evidence.get("current_configuration",{}).get("ready") and re.search(
        r"configuration audit|config(?:uration)? visibility|secret visibility|verify (?:the )?(?:api key|environment variables)|minimal model invocation",
        next_test,re.I):
        return False,"completed_configuration_recheck"
    return True,"accepted"

def safe_report(evidence,reason):
    plan=agenda(evidence)
    return {"action":"report","run_id":None,
            "diagnosis":"AI-003 controller rejected model proposal: "+reason,
            "hypothesis":"Failure-stage evidence and local exception signatures may support targeted diagnosis; no root cause assumed.",
            "next_test":("Inspect eligible current failure IDs and classify exception signatures: "+str(plan["eligible_run_ids"]) if plan["eligible_run_ids"] else
                         "Review historical exception signatures against subsequent successful runs. No current failed run eligible for retry.")}
