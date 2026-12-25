"""Deterministic next research focus, not an authorization to modify trading code."""

def choose_focus(evidence,tasks):
    active_failures=[r for r in evidence.get("failure_diagnostics",[]) if not r.get("superseded",True)]
    if active_failures:
        return {"task_id":"AI-003","phase":"diagnose_current_failure",
                "reason":"New unsuperseded allowlisted CI failure",
                "eligible_run_ids":[r["run_id"] for r in active_failures],
                "next_action":"Investigate sanitized error evidence; only an independently tested allowlisted research CI fix may be committed directly to ea-ci"}
    trade_audit=evidence.get("trade_audit") or {}
    if trade_audit.get("status")=="analyzed" and trade_audit.get("training_only") is True:
        arms_audit=trade_audit.get("arms") or {}
        traded_years=set()
        for arm in arms_audit.values():
            if arm.get("trades",0)>0:
                traded_years.update((arm.get("by_year") or {}).keys())
        if traded_years and traded_years.isdisjoint({"2024","2025"}):
            return {"task_id":"AI-004","phase":"verify_training_coverage",
                    "reason":"Training interval extends to April 2025 but observed trade ledgers show no 2024 or 2025 trades; cause unverified",
                    "eligible_run_ids":[],
                    "next_action":"Audit 2024 and Jan-Apr 2025 source-bar coverage, intermediate M5 signal counts and filter rejection reasons before any threshold changes or new experiments"}
    gate=evidence.get("performance_gate") or {}
    arms=gate.get("arms") or []
    if arms and not gate.get("strategy_approved",False):
        return {"task_id":"AI-004","phase":"training_hypothesis",
                "reason":"Infrastructure is healthy but all tested research candidates are unapproved",
                "eligible_run_ids":[],
                "next_action":"Define one falsifiable training-only hypothesis and auditable experiment with baseline; edit only approved research code on ea-ci and verify CI, never open a PR"}
    return {"task_id":tasks.get("active_task","AI-003"),"phase":"evidence_blocked",
            "reason":"No active CI failure and insufficient verified training metrics",
            "eligible_run_ids":[],
            "next_action":"Identify exact missing training artifact or historical evidence without inventing new metrics"}

def record_focus(evidence,tasks):
    focus=choose_focus(evidence,tasks)
    # Never mutate the human-reviewed task registry or mark anything done.
    return focus
