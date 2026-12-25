"""Deterministic next research focus, not an authorization to modify trading code."""
from math import isfinite

def choose_focus(evidence,tasks):
    active_failures=[r for r in evidence.get("failure_diagnostics",[]) if not r.get("superseded",True)]
    if active_failures:
        return {"task_id":"AI-003","phase":"diagnose_current_failure",
                "reason":"New unsuperseded allowlisted CI failure",
                "eligible_run_ids":[r["run_id"] for r in active_failures],
                "next_action":"Investigate sanitized error evidence and propose review-only CI patch"}
    gate=evidence.get("performance_gate") or {}
    arms=gate.get("arms") or []
    if arms and not gate.get("strategy_approved",False):
        return {"task_id":"AI-004","phase":"training_hypothesis",
                "reason":"Infrastructure is healthy but all tested research candidates are unapproved",
                "eligible_run_ids":[],
                "next_action":"Define one falsifiable training-only hypothesis, identify frozen baseline and required trade-level evidence; request reviewed experiment PR"}
    return {"task_id":tasks.get("active_task","AI-003"),"phase":"evidence_blocked",
            "reason":"No active CI failure and insufficient verified training metrics",
            "eligible_run_ids":[],
            "next_action":"Identify exact missing training artifact or historical evidence without inventing new metrics"}

def record_focus(evidence,tasks):
    focus=choose_focus(evidence,tasks)
    # Never mutate the human-reviewed task registry or mark anything done.
    return focus
