"""Credential-isolated direct study commit. One validated JSON study, never EA."""
import hashlib
import json
import os
import subprocess
from pathlib import Path
from autonomous_study import result_document,CATALOG,stable_id

REPO="repos/ayabenz/mt5"
REPORT=Path("agent-input/training-four-arm-audit-v3.json")

def api(method,path,data=None):
    command=["gh","api","--method",method,path]
    if data is not None:
        command+=["--input","-"]
    out=subprocess.check_output(command,
        input=json.dumps(data).encode() if data is not None else None,timeout=50)
    return json.loads(out) if out else {}

def checked(document,report):
    if not isinstance(document,dict) or set(document)!={
        "schema_version","study_id","source_run_id","study","hypothesis",
        "training_only","validation_evaluated","holdout_evaluated",
        "strategy_approved","simulation_changed","risk_limits_unchanged",
        "interpretation","results","result_sha256"}:
        raise ValueError("Study schema mismatch")
    study=document["study"]
    run=document["source_run_id"]
    if study not in CATALOG or type(run) is not int or document["study_id"]!=stable_id(run,study):
        raise ValueError("Unsupported study identity")
    expected=result_document(run,study,report)
    digest=hashlib.sha256(json.dumps(expected,sort_keys=True,allow_nan=False).encode()).hexdigest()
    if document["result_sha256"]!=digest or {k:v for k,v in document.items() if k!="result_sha256"}!=expected:
        raise ValueError("Study result differs from source evidence")
    if not (document["training_only"] is True and document["risk_limits_unchanged"] is True and
            document["strategy_approved"] is False and document["holdout_evaluated"] is False):
        raise ValueError("Study risk or data boundary violated")
    return expected

def publish():
    path=Path("study/autonomous-study.json")
    if not path.is_file():
        print("No new study; no commit")
        return
    doc=json.loads(path.read_text())
    if not REPORT.is_file() or REPORT.stat().st_size>20_000_000:
        raise ValueError("Verified source report missing")
    checked(doc,json.loads(REPORT.read_text()))
    source=doc["source_run_id"]
    latest=api("GET",REPO+"/actions/workflows/dukascopy-v3-training.yml/runs?branch=ea-ci&status=completed&per_page=5")
    success=[x for x in latest.get("workflow_runs",[]) if x.get("conclusion")=="success"]
    if not success or max(x["id"] for x in success)!=source:
        raise ValueError("Training run changed since study selection")
    file="research/agent_studies/study_"+doc["study_id"]+".json"
    head=api("GET",REPO+"/git/ref/heads/ea-ci")["object"]["sha"]
    base_tree=api("GET",REPO+"/git/commits/"+head)["tree"]["sha"]
    tree=api("GET",REPO+"/git/trees/"+base_tree+"?recursive=1")
    existing={x.get("path") for x in tree.get("tree",[])}
    if file in existing:
        print("Study already committed; no duplicate")
        return
    if tree.get("truncated"):
        raise ValueError("Repository tree truncated")
    normalized=json.dumps(doc,sort_keys=True,allow_nan=False,indent=2)+"\n"
    newtree=api("POST",REPO+"/git/trees",{
        "base_tree":base_tree,
        "tree":[{"path":file,"mode":"100644","type":"blob","content":normalized}]})
    commit=api("POST",REPO+"/git/commits",{
        "message":"research(ai): "+doc["study"]+" training diagnostic for run "+str(source),
        "tree":newtree["sha"],"parents":[head]})
    api("PATCH",REPO+"/git/refs/heads/ea-ci",{"sha":commit["sha"],"force":False})
    print("Autonomous study committed directly to ea-ci:",commit["sha"])
    # GITHUB_TOKEN pushes do not trigger further push workflows. Continue through
    # GitHub's explicit workflow_dispatch exception, bounded by the study catalog.
    remaining=[candidate for candidate in CATALOG
               if "research/agent_studies/study_"+stable_id(source,candidate)+".json"
                  not in existing and candidate!=doc["study"]]
    if remaining:
        api("POST",REPO+"/actions/workflows/custom-ai-scheduler.yml/dispatches",{
            "ref":"main","inputs":{"force_recheck":"true"}})
        print("Autonomous continuation dispatched; pending studies:",len(remaining))
    else:
        print("Finite study catalog completed; no more dispatches")

if __name__=="__main__":publish()
