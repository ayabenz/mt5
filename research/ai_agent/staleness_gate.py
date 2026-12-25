"""Skip duplicate model calls when source commit and evidence are unchanged."""
import hashlib
import json
import os
from pathlib import Path

OUT=Path("agent-output")

def fingerprint(evidence):
    canonical=json.dumps(evidence,sort_keys=True,separators=(",",":"),allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()

def evaluate(sha,evidence,records):
    digest=fingerprint(evidence)
    reusable=next((r for r in reversed(records) if
        r.get("sha")==sha and
        r.get("evidence_sha256")==digest and
        (r.get("outcomes") or {}).get("model_step")=="success"),None)
    return {"changed":reusable is None,"evidence_sha256":digest,
            "reused_run":reusable.get("run_id") if reusable else None}

def main():
    OUT.mkdir(exist_ok=True)
    evidence=json.loads((OUT/"evidence.json").read_text())
    history=json.loads((OUT/"journal-history.json").read_text())
    result=evaluate(os.environ["GITHUB_SHA"],evidence,history)
    (OUT/"freshness-audit.json").write_text(json.dumps(result,indent=2))
    with open(os.environ["GITHUB_OUTPUT"],"a") as out:
        out.write("changed="+str(result["changed"]).lower()+"\n")
    print("Evidence changed:",result["changed"],"; cached model run:",result["reused_run"])

if __name__=="__main__":
    main()
