"""Deterministic next research focus, not an authorization to modify trading code."""

def all_isolated_training_arms_unprofitable(trade_audit):
    """Require every frozen arm and every training calendar episode before concluding."""
    if trade_audit.get("status")!="analyzed" or trade_audit.get("training_only") is not True:
        return False
    arms=trade_audit.get("arms") or {}
    if set(arms)!={"baseline","relative_volume_ge_1p2","body_strength_ge_0p50","both_filters"}:
        return False
    for arm in arms.values():
        years=arm.get("isolated_years") or {}
        if set(years)!={"2023","2024","2025"}:
            return False
        for row in years.values():
            pf=row.get("profit_factor")
            pnl=row.get("net_closed_pnl_idr")
            if row.get("status")!="independent_training_diagnostic":
                return False
            if type(pf) not in (float,int) or not (0<=pf<1):
                return False
            if type(pnl) not in (float,int) or pnl>=0 or row.get("trades",0)<1:
                return False
    return True

def confirmed_early_dd_halt(trade_audit):
    """Only classify halt as confirmed when source-year bars and signals exist."""
    if trade_audit.get("status")!="analyzed" or trade_audit.get("training_only") is not True:
        return False
    baseline=(trade_audit.get("arms") or {}).get("baseline") or {}
    bars=trade_audit.get("training_m1_bars_by_year") or {}
    signals=baseline.get("m5_signals_by_year") or trade_audit.get("m5_signals_unfiltered_by_year") or {}
    return (baseline.get("halted_by_total_dd") is True and
            any(bars.get(y,0)>0 and signals.get(y,0)>0 for y in ("2024","2025")))

def choose_focus(evidence,tasks):
    active_failures=[r for r in evidence.get("failure_diagnostics",[]) if not r.get("superseded",True)]
    if active_failures:
        return {"task_id":"AI-003","phase":"diagnose_current_failure",
                "reason":"New unsuperseded allowlisted CI failure",
                "eligible_run_ids":[r["run_id"] for r in active_failures],
                "next_action":"Investigate sanitized error evidence; only an independently tested allowlisted research CI fix may be committed directly to ea-ci"}
    trade_audit=evidence.get("trade_audit") or {}
    if all_isolated_training_arms_unprofitable(trade_audit):
        return {"task_id":"AI-004","phase":"diagnose_negative_expectancy",
                "reason":"All 12 frozen independent training-year episodes have PF below 1 and negative net PnL; cannot select profitable arm",
                "eligible_run_ids":[],
                "next_action":"Investigate bid/ask execution costs, entry/exit chronology, stop/take ratio and signal-filter rejection on training only; retain all DD limits, do not change strategy on unverified evidence"}
    if confirmed_early_dd_halt(trade_audit):
        return {"task_id":"AI-004","phase":"analyze_early_risk_halt",
                "reason":"Verified 2024/2025 source bars and M5 signals exist, but baseline continuous simulation halted at total 10% equity drawdown during 2023",
                "eligible_run_ids":[],
                "next_action":"Inspect earliest 2023 max-DD event, stop/take chronology, signal-to-entry rejection causes, and broker-cost assumptions; retain max DD <=10% and do not optimize holdout"}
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
