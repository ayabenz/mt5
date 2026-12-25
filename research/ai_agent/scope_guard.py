"""Deterministic scope control. No model prose can authorize a new action."""
import re
from research_focus import confirmed_early_dd_halt, all_isolated_training_arms_unprofitable

def agenda(evidence):
    current=[r["run_id"] for r in evidence.get("failure_diagnostics",[]) if not r["superseded"]]
    if current:
        return {"kind":"diagnose_ci_failure","eligible_run_ids":current}
    focus=(evidence.get("trade_audit") or {})
    if all_isolated_training_arms_unprofitable(focus):
        return {"kind":"diagnose_negative_expectancy","eligible_run_ids":[]}
    if confirmed_early_dd_halt(focus):
        return {"kind":"analyze_early_risk_halt","eligible_run_ids":[]}
    if focus.get("status")=="analyzed" and focus.get("training_only") is True:
        trade_years=set()
        for arm in (focus.get("arms") or {}).values():
            if arm.get("trades",0)>0:
                trade_years.update((arm.get("by_year") or {}).keys())
        if trade_years and trade_years.isdisjoint({"2024","2025"}):
            return {"kind":"verify_training_coverage","eligible_run_ids":[]}
    performance=evidence.get("performance_gate") or {}
    if performance.get("arms") and performance.get("strategy_approved") is not True:
        return {"kind":"design_training_hypothesis","eligible_run_ids":[]}
    return {"kind":"gather_missing_research_evidence","eligible_run_ids":[]}

def validate_scope(decision,evidence):
    plan=agenda(evidence)
    if decision["action"]=="retry_failed" and decision["run_id"] not in plan["eligible_run_ids"]:
        return False,"retry_not_in_current_agenda"
    # Hard limit: never propose relaxing maximum equity DD, daily stop or per-trade risk.
    risk_proposal=" ".join(str(decision.get(k,"")) for k in ("diagnosis","hypothesis","next_test"))
    if (re.search(r"\b(?:relax|raise|increase|widen|disable|remove|bypass|temporary)\b.{0,110}\b(?:drawdown|dd|risk limit|loss limit)\b",risk_proposal,re.I) or
        re.search(r"\b(?:1[1-9]|[2-9][0-9])\s*%\s*(?:max(?:imum)?\s*)?(?:dd|drawdown)\b",risk_proposal,re.I)):
        return False,"risk_limit_weakening"
    # No manufactured CI failures, unnecessary manual approvals or new PR requests.
    if decision["action"]=="report" and plan["kind"] in ("diagnose_negative_expectancy","analyze_early_risk_halt","verify_training_coverage","design_training_hypothesis"):
        if re.search(r"\b(?:generate|trigger|introduce|re-introduce)\b.{0,50}\b(?:failed?|failure)\b|\b(?:manually? approve|approval)\b.{0,35}\bAI-003\b|\b(?:create|request|open)\b.{0,24}\bPR\b",decision["next_test"],re.I):
            return False,"superseded_ci_or_pr_reproposal"
    # Text is advisory only. Catch repeated configuration proposals when ready.
    next_test=decision["next_test"]
    if evidence.get("current_configuration",{}).get("ready") and re.search(
        r"configuration audit|config(?:uration)? visibility|secret visibility|verify (?:the )?(?:api key|environment variables)|minimal model invocation",
        next_test,re.I):
        return False,"completed_configuration_recheck"
    return True,"accepted"

def safe_report(evidence,reason):
    plan=agenda(evidence)
    if plan["kind"]=="diagnose_ci_failure":
        next_test="Inspect eligible current failure IDs and sanitized signatures: "+str(plan["eligible_run_ids"])
        diagnosis="AI-003 controller rejected model proposal: "+reason
    elif plan["kind"]=="diagnose_negative_expectancy":
        next_test="Inspect training-only entry/exit chronology and bid/ask cost assumptions; compare observed win rate to break-even win rate with unchanged 2%/5%/10% protection. No parameter optimization, validation/holdout use or PR."
        diagnosis="AI-004 controller rejected an unsupported action: "+reason
    elif plan["kind"]=="analyze_early_risk_halt":
        next_test="Analyze 2023 stop/take and earliest 10% equity halt; if studying later training years, use independent yearly diagnostics with a fresh equity state per year while retaining 2% per trade, 5% daily and 10% total DD. Never aggregate yearly episodes as one continuous backtest."
        diagnosis="AI-004 controller rejected stale CI/PR recommendation: "+reason
    elif plan["kind"]=="verify_training_coverage":
        next_test="Audit source-bar counts and M5 signal/filter-rejection counts for 2024 through April 2025. Do not tune filters or claim missing data without evidence."
        diagnosis="AI-004 controller rejected stale CI/PR recommendation: "+reason
    elif plan["kind"]=="design_training_hypothesis":
        next_test="Define one falsifiable training-only hypothesis after verifying source-data coverage and costs; do not open PRs or tune holdout."
        diagnosis="AI-004 controller rejected stale CI/PR recommendation: "+reason
    else:
        next_test="Identify missing training-only artifacts and coverage before choosing experiments."
        diagnosis="Research controller rejected model proposal: "+reason
    return {"action":"report","run_id":None,"diagnosis":diagnosis,
            "hypothesis":"Existing evidence cannot justify the rejected action; compare only reproducible training evidence.",
            "next_test":next_test}
