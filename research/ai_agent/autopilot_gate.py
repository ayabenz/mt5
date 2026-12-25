"""Idempotent event-driven research gate. No model calls or repository writes."""
import hashlib
import json
import os
import subprocess
from pathlib import Path
from memory import load_records

WORKFLOWS=(
    "custom-ai-agent.yml",
    "dukascopy-training-ablation.yml",
    "dukascopy-trade-tick-reconciliation.yml",
    "dukascopy-v3-training.yml",
)

def signature(snapshot, approved_source_sha):
    canonical=json.dumps({"workflows":snapshot,"approved_source_sha":approved_source_sha},
                         sort_keys=True,separators=(",",":"),allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()

def should_run(current_signature, journal):
    # The latest attempt (including failure) consumes this exact evidence version.
    # Do not endlessly burn minutes or tokens on repeat failures.
    return not any(r.get("upstream_signature")==current_signature for r in journal)

def collect():
    observations={}
    for workflow in WORKFLOWS:
        path=f"repos/ayabenz/mt5/actions/workflows/{workflow}/runs?branch=ea-ci&status=completed&per_page=1"
        data=json.loads(subprocess.check_output(["gh","api",path],timeout=35))
        runs=data.get("workflow_runs",[])
        if not runs:
            raise ValueError("Missing workflow history: "+workflow)
        run=runs[0]
        observations[workflow]={
            "id":run["id"],"attempt":run["run_attempt"],
            "head_sha":run["head_sha"],"status":run["status"],
            "conclusion":run["conclusion"]}
    return observations

def main():
    approved=os.environ["APPROVED_SOURCE_SHA"]
    if len(approved)!=64 or any(c not in "0123456789abcdef" for c in approved):
        raise ValueError("Invalid pinned source")
    observed=collect()
    fingerprint=signature(observed,approved)
    eligible=should_run(fingerprint,load_records())
    force=os.environ.get("FORCE_RECHECK","false").strip().lower()=="true"
    eligible=eligible or force
    out=Path("agent-output")
    out.mkdir(exist_ok=True)
    (out/"upstream-audit.json").write_text(json.dumps(
      {"upstream_signature":fingerprint,"new_evidence":eligible,"forced":force,
       "observed":observed},sort_keys=True,indent=2))
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:
        f.write("run="+str(eligible).lower()+"\n")
    print("New research evidence:",eligible)

if __name__=="__main__":
    main()
