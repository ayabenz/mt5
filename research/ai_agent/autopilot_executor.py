"""Dispatch one reviewed training-only V3 experiment; never trade."""
import json
import subprocess
from pathlib import Path

WORKFLOW="dukascopy-v3-training.yml"
SOURCE_PATHS={"research/dukascopy/backtest_v3.py",
              "research/dukascopy/training_ablation_v3.py",
              "research/dukascopy/test_backtest_v3.py"}

def eligible(head_sha,runs,changed_files,merged_commit_shas,compare_status):
    if len(head_sha)!=40 or any(x not in "0123456789abcdef" for x in head_sha):
        return "invalid_sha"
    if any(x.get("head_sha")==head_sha for x in runs):
        return "already_dispatched"
    if head_sha not in merged_commit_shas:
        return "unreviewed_source"
    if compare_status!="ahead":
        return "invalid_compare"
    if not SOURCE_PATHS.intersection(changed_files):
        return "no_relevant_source_change"
    return "dispatch_training"

def api(path):
    return json.loads(subprocess.check_output(["gh","api",path],timeout=35))

def main():
    root="repos/ayabenz/mt5"
    head=api(root+"/branches/ea-ci")["commit"]["sha"]
    runs=api(root+"/actions/workflows/"+WORKFLOW+"/runs?branch=ea-ci&per_page=10")["workflow_runs"]
    if not runs: raise RuntimeError("No audited training baseline")
    prior_sha=runs[0]["head_sha"]
    approved=api(root+"/pulls?state=closed&base=ea-ci&per_page=100")
    merged={p.get("merge_commit_sha") for p in approved if p.get("merged_at") and p.get("base",{}).get("ref")=="ea-ci"}
    if any(x.get("head_sha")==head for x in runs):
        reason="already_dispatched"
    elif head not in merged:
        reason="unreviewed_source"
    else:
        comparison=api(root+"/compare/"+prior_sha+"..."+head)
        if len(comparison.get("files",[]))>=300:
            reason="compare_truncated"
        else:
            changed={f["filename"] for f in comparison.get("files",[])}
            reason=eligible(head,runs,changed,merged,comparison.get("status"))
    record={"action":reason,"reviewed_sha":head,"workflow":WORKFLOW,
            "branch":"ea-ci","training_only":True,"dispatched":False}
    if reason=="dispatch_training":
        subprocess.run(["gh","api","--method","POST",root+"/actions/workflows/"+WORKFLOW+"/dispatches",
                        "-f","ref=ea-ci"],check=True,timeout=45)
        record["dispatched"]=True
    out=Path("agent-output")
    out.mkdir(exist_ok=True)
    (out/"experiment-action.json").write_text(json.dumps(record,indent=2))
    print("Training action:",reason)

if __name__=="__main__":
    main()
