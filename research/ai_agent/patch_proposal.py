"""Request a diff for review only; never apply or execute LLM-generated code."""
import json
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path

from scope_guard import agenda
from memory import read_json
from ai_provider import settings,NoRedirect

OUT=Path("agent-output")
ROOT=Path(__file__).resolve().parents[2]
# Only sources used for CI diagnosis, NOT EA, risk controls, workflows or tests.
TARGETS={
    "dukascopy-trade-tick-reconciliation.yml":"research/dukascopy/trade_tick_reconciliation.py",
    "dukascopy-v3-training.yml":"research/dukascopy/training_ablation_v3.py",
    "dukascopy-training-ablation.yml":"research/dukascopy/training_ablation.py",
}
LIMIT=12000

def validate(obj, eligible):
    if not isinstance(obj,dict) or set(obj)!={"action","target_file","unified_diff","diagnosis","test_plan"}:
        raise ValueError("invalid proposal schema")
    if obj["action"] not in {"no_change","propose_patch"}:
        raise ValueError("invalid action")
    if obj["action"]=="no_change":
        if obj["target_file"] is not None or obj["unified_diff"] is not None:
            raise ValueError("invalid no-change")
    else:
        if obj["target_file"] not in eligible:
            raise ValueError("path not eligible")
        p=obj["unified_diff"]
        path=obj["target_file"]
        if not isinstance(p,str) or len(p)>LIMIT or len(p)<16:
            raise ValueError("invalid diff length")
        if not p.startswith("--- a/"+path+"\n+++ b/"+path+"\n") or "\x00" in p or "\r" in p:
            raise ValueError("invalid patch headers")
        if "\n@@ " not in p or p.count("\n--- ")>0 or p.count("\n+++ ")>1:
            raise ValueError("invalid patch hunks")
    for field in ("diagnosis","test_plan"):
        if not isinstance(obj[field],str) or not 5<=len(obj[field])<=1000:
            raise ValueError("invalid proposal description")
    return obj

def plan(evidence):
    active=set(agenda(evidence)["eligible_run_ids"])
    candidates=[r for r in evidence.get("failure_diagnostics",[])
                if r["run_id"] in active and r["workflow"] in TARGETS]
    return candidates[:1]

def request_patch(evidence, key):
    endpoint,model,_=settings()
    candidates=plan(evidence)
    if not candidates:
        return {"action":"no_change","target_file":None,"unified_diff":None,
                "diagnosis":"No current allowlisted CI failure; historical failures are superseded.",
                "test_plan":"Wait for a new verified failure. Do not modify baseline or retry historical runs."}
    current=candidates[0]
    path=TARGETS[current["workflow"]]
    source=(ROOT/path).read_text()
    if len(source.encode())>14000:
        raise ValueError("source too large for bounded context")
    system=("You are a CI repair proposal author. Return ONLY JSON with exactly action, "
      "target_file, unified_diff, diagnosis, test_plan. action=no_change or propose_patch; "
      "for no_change target_file and unified_diff are null. For propose_patch output a true "
      "unified diff beginning --- a/PATH newline +++ b/PATH, with at least one @@ hunk. "
      "Do NOT change trading logic, risk limits, trading windows, data splits, or filters. "
      "Prefer no_change when root cause cannot be established. No other paths. "
      "This is advisory text only and will not be applied automatically.")
    user={"active_failure":current,"path":path,"source":source,
          "constraints":"No model-generated code execution, no holdout/validation changes, PR review required."}
    data={"model":model,"messages":[{"role":"system","content":system},
                {"role":"user","content":json.dumps(user,ensure_ascii=True)}],"max_tokens":3500}
    req=urllib.request.Request(endpoint,method="POST",data=json.dumps(data).encode(),
              headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=90) as resp:
            raw=resp.read(100000)
        content=json.loads(raw)["choices"][0]["message"]["content"]
        if not isinstance(content,str):
            raise ValueError("non-text proposal")
        return validate(json.loads(content),{path})
    except urllib.error.HTTPError as exc:
        raise RuntimeError("Proposal endpoint HTTP "+str(exc.code)) from None

def main():
    evidence=read_json(OUT/"evidence.json")
    if evidence is None: raise ValueError("evidence missing")
    key=os.environ.get("NVIDIA_API_KEY","")
    if not key: raise ValueError("API key missing")
    proposal=request_patch(evidence,key)
    (OUT/"patch-proposal.json").write_text(json.dumps(proposal,ensure_ascii=True,indent=2))
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"],"a") as f:
            f.write("proposed="+str(proposal["action"]=="propose_patch").lower()+"\n")
    print("Proposal status:",proposal["action"])

if __name__=="__main__":
    sys.exit(main())
