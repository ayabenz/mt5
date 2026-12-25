"""Scheduled campaign-resume watchdog. No trade authority or access to training ticks.

Dispatch only after a complete, auditable generation and at most one newly
started campaign per UTC day. A failure is NOT treated as a profit signal.
"""
import json
import subprocess
import base64
from datetime import datetime,timezone
from research_manager import BUDGET,LEGACY,NEW_ROOT,REQUIRED_RISK,audit,can_start_campaign,directory

REPO="repos/ayabenz/mt5"
WORKFLOW="ai-strategy-lab.yml"

def gh(path):
    return json.loads(subprocess.check_output(["gh","api",path],timeout=40))

def status(repo_tree,runs,records_by_generation,now):
    """Pure decision gate; all source evidence must be complete and verified."""
    if any(x.get("status")!="completed" for x in runs):
        return {"action":"active","reason":"Existing research run ongoing"}
    latest=runs[0] if runs else None
    if latest is not None and latest.get("conclusion")=="failure":
        return {"action":"blocked_failure","reason":"Engineering failure needs diagnosis"}
    gens=sorted(records_by_generation)
    if not gens or 1 not in gens:
        raise ValueError("Missing immutable first campaign")
    top=max(gens)
    for g in range(1,top+1):
        rows=records_by_generation.get(g,[])
        if len(rows)!=BUDGET or set(r["experiment_sequence"] for r in rows)!=set(range(1,BUDGET+1)):
            if g==top and 0<len(rows)<BUDGET:
                return {"action":"incomplete_campaign","reason":"A bounded campaign has incomplete research"}
            raise ValueError("Unverified campaign history")
        audit(g,rows)
    starts=[r[0]["campaign_started_at_utc"] for g,r in records_by_generation.items()
            if g>=2 and r and r[0].get("campaign_started_at_utc")]
    if not can_start_campaign(starts,now):
        return {"action":"daily_budget","reason":"One new campaign started this UTC day"}
    return {"action":"dispatch_next_generation","generation":top+1,
            "reason":"Completed previous campaign, awaiting fresh structurally new tests"}

def read_evidence():
    tree=gh(REPO+"/git/trees/ea-ci?recursive=1")
    if tree.get("truncated"):raise ValueError("Incomplete GitHub tree")
    paths=[x["path"] for x in tree["tree"] if x.get("type")=="blob"
           and x["path"].endswith(".json") and "/experiment_" in x["path"]]
    records={}
    for p in paths:
        if p.startswith(LEGACY+"/experiment_"):
            g=1
        elif p.startswith(NEW_ROOT+"/generation_") and "/experiment_" in p:
            g=int(p.split("/generation_")[1][:3])
        else:continue
        raw=gh(REPO+"/contents/"+p+"?ref=ea-ci")
        if raw.get("encoding")!="base64":raise ValueError("Missing provenance")
        d=json.loads(base64.b64decode(raw["content"]))
        if d.get("risk_policy")!=REQUIRED_RISK or d.get("training_only") is not True:
            raise ValueError("Risk/data boundary violated")
        records.setdefault(g,[]).append(d)
    return tree,records

def main():
    now=datetime.now(timezone.utc)
    runs=gh(REPO+"/actions/workflows/"+WORKFLOW+"/runs?branch=ea-ci&per_page=12")["workflow_runs"]
    tree,records=read_evidence()
    decision=status(tree,runs,records,now)
    print("GENERATION_WATCHDOG",json.dumps(decision,sort_keys=True))
    if decision["action"]=="dispatch_next_generation":
        # Repo scope and workflow reference are constants, not AI-supplied.
        raw=subprocess.run(["gh","api","--method","POST",
            REPO+"/actions/workflows/"+WORKFLOW+"/dispatches",
            "-f","ref=ea-ci","-f","inputs[continue_research]=true"],
            check=True,timeout=45)
        print("NEXT_GENERATION_DISPATCHED",decision["generation"])

if __name__=="__main__":
    main()
