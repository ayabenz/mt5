"""Conservative scheduled watchdog for autonomous strategy research.

No strategy/model calls, no live account. At most one rerun of a failed run
when its failure belongs to an explicit transient infrastructure step.
"""
import json
import os
import subprocess
from pathlib import Path

REPO="repos/ayabenz/mt5"
WORKFLOW="ai-strategy-lab.yml"
TRANSIENT_STEPS=frozenset({
    "Fetch exact ea-ci source",
    "Fetch exact trusted source",
    "Fetch trusted publisher",
    "Install fixed research dependencies",
    "Dependencies",
    "Policy dependencies",
    "Fetch ONLY 2023-Apr 2025 training market shards",
    "Run actions/download-artifact@v4",
    "Run actions/upload-artifact@v4",
})
MAX_STUDIES=12

def classify(runs, jobs, study_count):
    """Fail closed, avoid an active overlapping run and all noninfra failures."""
    if not 0 <= study_count <= MAX_STUDIES:
        raise ValueError("Invalid research budget inventory")
    if study_count>=MAX_STUDIES:
        return "completed_budget",None
    if any(r.get("status") in ("queued","pending","in_progress","requested","waiting") for r in runs):
        return "active_run",None
    if not runs:
        return "no_runs",None
    latest=max(runs,key=lambda r:r["id"])
    if latest.get("conclusion")!="failure":
        return "not_failed",None
    if latest.get("run_attempt")!=1:
        return "retry_exhausted",None
    if latest.get("head_branch")!="ea-ci" or latest.get("event") not in ("workflow_dispatch","push"):
        return "unsafe_source",None
    failed=[step.get("name") for j in jobs if j.get("conclusion")=="failure"
            for step in j.get("steps",[]) if step.get("conclusion")=="failure"]
    if len(failed)!=1 or failed[0] not in TRANSIENT_STEPS:
        return "nontransient_or_unknown_failure",None
    return "retry_transient_once",latest["id"]

def github(path):
    return json.loads(subprocess.check_output(["gh","api",path],timeout=30))

def published_count():
    tree=github(REPO+"/git/trees/ea-ci?recursive=1")
    if tree.get("truncated"):
        raise ValueError("Incomplete tree")
    files=[f["path"] for f in tree["tree"] if f.get("type")=="blob" and
           f["path"].endswith(".json") and "/experiment_" in f["path"]]
    gens=[int(p.split("/generation_")[1][:3]) for p in files
          if p.startswith("research/strategy_campaigns/generation_")]
    if gens:
        prefix="research/strategy_campaigns/generation_%03d/experiment_"%max(gens)
    else:
        prefix="research/strategy_experiments_risk2_dailydd5/experiment_"
    return sum(p.startswith(prefix) for p in files)

def main():
    rows=github(REPO+"/actions/workflows/"+WORKFLOW+"/runs?branch=ea-ci&per_page=12").get("workflow_runs",[])
    if not isinstance(rows,list):raise ValueError("Missing workflow runs")
    completed=sorted((r for r in rows if r.get("status")=="completed"),key=lambda x:x["id"],reverse=True)
    last=completed[0] if completed else None
    jobs=github(REPO+"/actions/runs/"+str(last["id"])+"/jobs?per_page=100").get("jobs",[]) if last and last.get("conclusion")=="failure" else []
    decision,run_id=classify(rows,jobs,published_count())
    report={"decision":decision,"run_id":run_id,
            "active_run":any(r.get("status")!="completed" for r in rows),
            "transient_retry_max_attempts":1,"live_trading":False}
    Path("agent-output").mkdir(exist_ok=True)
    Path("agent-output/strategy-watchdog.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Strategy lab watchdog:",decision,run_id)
    if decision=="retry_transient_once" and os.environ.get("WATCHDOG_APPLY")=="true":
        # GitHub reruns increment run_attempt, so the same failure can never be
        # retried a second time by this watchdog.
        subprocess.run(["gh","run","rerun",str(run_id),"--failed","--repo","ayabenz/mt5"],
                       check=True,timeout=45)
        print("One bounded rerun requested:",run_id)

if __name__=="__main__":
    main()
