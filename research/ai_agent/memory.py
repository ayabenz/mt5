"""Persistent journal: public GitHub issue #3, no secrets, bounded model context."""
import json
import os
import subprocess
from collections import Counter
from pathlib import Path
from scope_guard import agenda
from research_focus import record_focus

ROOT = Path(__file__).resolve().parent
OUT = Path("agent-output")
ISSUE = "repos/ayabenz/mt5/issues/3/comments"
MARKER = "AI_AGENT_JOURNAL_V1\n"
# Conservative UTF-8 bytes proxy, not a provider tokenizer.
INPUT_BYTES = 22000
OUTPUT_TOKENS = 3000

def compact(records):
    result = []
    for r in records[-8:]:
        d = r.get("decision") or {}
        result.append({"run_id":r.get("run_id"),"attempt":r.get("attempt"),
                       "sha":r.get("sha"),"outcomes":r.get("outcomes"),
                       "active_task":r.get("active_task"),
                       "config_audit":r.get("config_audit"),
                       "decision":{k:(v[:450] if isinstance(v,str) else v)
                                   for k,v in d.items() if k in
                                   {"action","run_id","diagnosis","hypothesis","next_test"}}})
    return result

def archive_index(records):
    """Scan all records, even when only a subset fits the model context."""
    counts = Counter()
    attempts = {}
    for record in records:
        for step, outcome in (record.get("outcomes") or {}).items():
            if outcome:
                counts[f"{step}:{outcome}"] += 1
        for row in (record.get("evidence") or {}).get("runs", []):
            if type(row.get("id")) is int:
                key = (row["id"], row.get("attempt", 1))
                attempts[key] = row
    return {"outcome_counts":dict(sorted(counts.items())),
            "unique_observed_workflow_attempts":len(attempts),
            "records_with_decisions":sum(bool(r.get("decision")) for r in records)}

def retrieve(records, evidence, active_task):
    """Deterministic retrieval by task and overlapping source run IDs."""
    current_ids = {r["id"] for r in evidence.get("runs", [])}
    recent = records[-4:]
    old = records[:-4]
    def score(record):
        ids = {r["id"] for r in (record.get("evidence") or {}).get("runs", [])}
        return (int(record.get("active_task")==active_task)*4 +
                int(bool(ids & current_ids))*3 + int(bool(record.get("decision")))*2)
    ranked = sorted(enumerate(old), key=lambda p:(score(p[1]),p[0]), reverse=True)
    selected = [r for _,r in ranked[:4] if score(r)>0]
    return compact(selected + recent)

def compact_model_tasks(tasks,focus):
    """Preserve active acceptance criteria, but summarize non-active task history."""
    selected=[]
    for item in tasks["tasks"]:
        row={k:item.get(k) for k in ("id","status","title")}
        if item.get("id")==focus["task_id"]:
            row["acceptance"]=item.get("acceptance",[])[:8]
            row["blockers"]=item.get("blockers",[])[:4]
            row["evidence"]=str(item.get("evidence",""))[:500]
        selected.append(row)
    return {"active_task":tasks["active_task"],"focus_task":focus["task_id"],
            "tasks":selected,"full_registry_in_journal":True}

def compact_model_evidence(evidence):
    """Bound model context while retaining per-year signal and drawdown flags."""
    result={k:evidence[k] for k in ("scope","limitations","current_configuration") if k in evidence}
    result["runs"]=sorted(evidence.get("runs",[]),key=lambda r:r.get("id",0),reverse=True)[:12]
    result["metrics"]=(evidence.get("metrics") or [])[:4]
    result["failure_diagnostics"]=(evidence.get("failure_diagnostics") or [])[:3]
    gate=evidence.get("performance_gate") or {}
    if gate:
        result["performance_gate"]={
            "training_only":gate.get("training_only"),
            "strategy_approved":gate.get("strategy_approved"),
            "arms":[{k:arm.get(k) for k in
                     ("arm","passes_numeric_targets","blockers","profit_factor_delta_from_baseline")}
                    for arm in gate.get("arms",[])[:4]]}
    trade=evidence.get("trade_audit") or {}
    if trade:
        arms={}
        for name,arm in list((trade.get("arms") or {}).items())[:4]:
            arms[name]={k:arm.get(k) for k in
                ("trades","net_pnl_idr","win_fraction","mean_realized_r_multiple","mean_winning_trade_idr","mean_losing_trade_idr",
                 "break_even_win_fraction_at_observed_payoffs","win_fraction_minus_break_even","longest_consecutive_loss",
                 "by_year","halted_by_total_dd","observed_max_dd_event_utc","m5_signals_by_year","isolated_years")}
        result["trade_audit"]={
            "status":trade.get("status"),"training_only":trade.get("training_only"),
            "strategy_approved":trade.get("strategy_approved"),
            "training_m1_bars_by_year":trade.get("training_m1_bars_by_year"),
            "m5_signals_unfiltered_by_year":trade.get("m5_signals_unfiltered_by_year"),
            "risk_halt_limitation":trade.get("risk_halt_limitation"),"arms":arms}
    return result

def build_context(evidence, records):
    prompt = (ROOT/"MASTER_PROMPT.md").read_text()
    tasks = json.loads((ROOT/"TASKS.json").read_text())
    focus = record_focus(evidence,tasks)
    # Reject oversized arbitrary input; don't silently omit untrusted required evidence.
    if len(json.dumps(evidence,ensure_ascii=True,allow_nan=False)) > INPUT_BYTES:
        raise ValueError("Required context exceeds budget")
    model_tasks=compact_model_tasks(tasks,focus)
    model_evidence=compact_model_evidence(evidence)
    recent = retrieve(records, evidence, focus["task_id"])
    index = archive_index(records)
    while True:
        context = {"tasks":model_tasks,"research_focus":focus,"controller_agenda":agenda(evidence),"current_evidence":model_evidence,"recent_journal":recent,
                   "archive_index":index,"journal_total":len(records),"journal_omitted":len(records)-len(recent)}
        payload = json.dumps(context, ensure_ascii=True, allow_nan=False)
        if len(prompt.encode())+len(payload.encode()) <= INPUT_BYTES:
            return prompt, context
        if not recent:
            raise ValueError("Required context exceeds budget")
        recent.pop(0)

def load_records():
    raw = subprocess.check_output(["gh","api","--paginate","--slurp",ISSUE+"?per_page=100"],timeout=90)
    pages = json.loads(raw)
    records = {}
    for page in pages:
        for c in page:
            body = c.get("body","")
            if c.get("user",{}).get("login") != "github-actions[bot]" or not body.startswith(MARKER):
                continue
            try:
                r = json.loads(body[len(MARKER):])
                if type(r["run_id"]) is int and type(r["attempt"]) is int:
                    records[(r["run_id"],r["attempt"])] = r
            except (ValueError, KeyError, TypeError):
                continue
    return sorted(records.values(), key=lambda r:(r["run_id"],r["attempt"]))

def read_json(path):
    return json.loads(path.read_text()) if path.is_file() else None

def current_evidence():
    evidence = read_json(OUT/"evidence.json")
    if evidence is None:
        raise ValueError("Missing current evidence")
    trades = read_json(OUT/"trade-audit.json")
    if trades is not None:
        evidence["trade_audit"] = trades
    performance = read_json(OUT/"performance-audit.json")
    if performance is not None:
        evidence["performance_gate"] = performance
    audit = read_json(OUT/"config-audit.json")
    if audit is not None:
        evidence["current_configuration"] = {k:audit[k] for k in ("activation","api_key_present","ready")}
    return evidence

def prepare():
    OUT.mkdir(exist_ok=True)
    records = load_records()
    (OUT/"journal-history.json").write_text(json.dumps(records,ensure_ascii=True))
    print("Journal records loaded:",len(records))
    evidence = current_evidence()
    prompt, context = build_context(evidence, records)
    audit = {"journal_total":len(records),"journal_omitted":context["journal_omitted"],
             "selected_runs":[{"run_id":r["run_id"],"attempt":r["attempt"]} for r in context["recent_journal"]],
             "input_bytes":len(prompt.encode())+len(json.dumps(context).encode())}
    (OUT/"context-audit.json").write_text(json.dumps(audit,indent=2))

def publish():
    # Only controller outputs; never publish raw logs or credentials.
    tasks = json.loads((ROOT/"TASKS.json").read_text())
    evidence = read_json(OUT/"evidence.json") or {}
    performance = read_json(OUT/"performance-audit.json")
    if performance is not None:
        evidence["performance_gate"] = performance
    trades = read_json(OUT/"trade-audit.json")
    if trades is not None:
        evidence["trade_audit"] = trades
    focus = record_focus(evidence,tasks)
    freshness=read_json(OUT/"freshness-audit.json")
    upstream=read_json(OUT/"upstream-audit.json")
    proposal=read_json(Path("proposal/patch-proposal.json"))
    proposal_summary=({"action":proposal.get("action"),"target_file":proposal.get("target_file")} if proposal else None)
    record = {"run_id":int(os.environ["GITHUB_RUN_ID"]),
              "attempt":int(os.environ["GITHUB_RUN_ATTEMPT"]),
              "sha":os.environ["GITHUB_SHA"],
              "upstream_signature":upstream.get("upstream_signature") if upstream else None,
              "evidence_sha256":freshness.get("evidence_sha256") if freshness else None,
              "freshness_audit":freshness,
              "upstream_audit":upstream,
              "active_task":tasks["active_task"],
              "research_focus":focus,
              "task_snapshot":tasks,
              "planned":["policy tests","collect training evidence","read journal",
                         "query model if enabled","retry only if explicitly authorized"],
              "outcomes":{"planner":os.environ["PLANNER_RESULT"],
                          "retry":os.environ["RETRY_RESULT"],
                          "propose":os.environ.get("PROPOSE_RESULT",""),
                          "publish_proposal":os.environ.get("PUBLISH_PROPOSAL_RESULT",""),
                          "model_step":os.environ["MODEL_STEP"],
                          "config_step":os.environ.get("CONFIG_STEP",""),
                          "policy_step":os.environ["POLICY_STEP"],
                          "evidence_step":os.environ["EVIDENCE_STEP"],
                          "performance_step":os.environ.get("PERFORMANCE_STEP",""),
                          "memory_step":os.environ["MEMORY_STEP"],
                          "retry_step":os.environ["RETRY_STEP"]},
              "evidence":read_json(OUT/"evidence.json"),
              "decision":read_json(OUT/"decision.json"),
              "context_audit":read_json(OUT/"context-audit.json"),
              "config_audit":read_json(OUT/"config-audit.json"),
              "api_health":read_json(OUT/"api-health.json"),
              "performance_audit":read_json(OUT/"performance-audit.json"),
              "trade_audit":read_json(OUT/"trade-audit.json"),
              "scope_audit":read_json(OUT/"scope-audit.json"),
              "proposal_summary":proposal_summary,
              "autonomous_study":(lambda r: {"study_id":r["study_id"],"study":r["study"],
                          "source_run_id":r["source_run_id"],
                          "risk_limits_unchanged":r["risk_limits_unchanged"]}
                          if r else None)(read_json(Path("study/autonomous-study.json"))),
              "study_result":os.environ.get("STUDY_RESULT",""),
              "study_publish_result":os.environ.get("STUDY_PUBLISH_RESULT",""),
              "notes":"Decision is proposed work, not executed experiment. Retry success means dispatch only."}
    existing=load_records()
    if any(r["run_id"]==record["run_id"] and r["attempt"]==record["attempt"] for r in existing):
        print("Journal record already exists")
        return
    body=MARKER+json.dumps(record,ensure_ascii=True,allow_nan=False,indent=2)
    if len(body)>60000:
        raise ValueError("Journal record exceeds GitHub comment limit")
    subprocess.run(["gh","api","--method","POST",ISSUE,"--input","-"],
                   input=json.dumps({"body":body}).encode(),stdout=subprocess.DEVNULL,
                   check=True,timeout=60)
    print("Persistent journal appended")

if __name__=="__main__":
    import sys
    {"prepare":prepare,"publish":publish}[sys.argv[1]]()
