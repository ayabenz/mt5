#!/usr/bin/env python3
"""Recover publish-only from immutable GitHub Actions artifacts, no backtest.

Never overwrite a different published sequence or mutate the risk policy.
If concurrent experiments filled the slot, archive verified recovered evidence
for a human-readable audit without counting it as a new experiment.
"""
import base64
import json
from pathlib import Path

from strategy_publish import api,check,main as publish_main,publish_json,REPO
from research_manager import directory

FAILED_RUN_ID=51844506530
def recover():
    plan=json.loads(Path("proposal/plan.json").read_text())
    report=json.loads(Path("results/report.json").read_text())
    record=check(plan,report)
    if record["generation"]!=7 or record["experiment_sequence"]!=2:
        raise ValueError("Recovery artifact does not match failed generation-7 experiment #2")
    expected=directory(7)+"/experiment_"+record["candidate_id"]+".json"
    tree=api("GET",REPO+"/git/trees/ea-ci?recursive=1")
    if tree.get("truncated"):
        raise ValueError("Cannot recover without full repository evidence")
    files={x["path"] for x in tree["tree"] if x.get("type")=="blob"}
    if expected in files:
        actual=api("GET",REPO+"/contents/"+expected+"?ref=ea-ci")
        previous=json.loads(base64.b64decode(actual["content"]))
        if previous!=record:
            raise ValueError("Candidate path exists with different report")
        print("RECOVERY_ALREADY_PUBLISHED_IDENTICALLY")
        return
    sequence_path=directory(7)+"/experiment_"
    current=[]
    for path in sorted(p for p in files if p.startswith(sequence_path)):
        blob=api("GET",REPO+"/contents/"+path+"?ref=ea-ci")
        prior=json.loads(base64.b64decode(blob["content"]))
        current.append(prior["experiment_sequence"])
    if len(current)==1 and current==[1]:
        print("RECOVERY_PUBLISHING_ORIGINAL_EXPERIMENT_2",flush=True)
        publish_main()
        return
    # Conflict: preserve the original valid research evidence, but do not
    # corrupt the immutable campaign sequence with another experiment #2.
    archive=f"research/strategy_recovery/run_{FAILED_RUN_ID}/verified_candidate.json"
    if archive in files:
        prior=api("GET",REPO+"/contents/"+archive+"?ref=ea-ci")
        if json.loads(base64.b64decode(prior["content"]))!=record:
            raise ValueError("Recovery archive conflicting immutable evidence")
        print("RECOVERY_ARCHIVE_ALREADY_EXISTS")
    else:
        publish_json(archive,{"failed_run_id":FAILED_RUN_ID,
            "original_generation":7,"original_experiment_sequence":2,
            "reason":"original_publish_failed_http_422; sequence_already_advanced",
            "not_counted_as_experiment":True,
            "strategy_approved":False,"training_only":True,
            "verified_record":record},
            "research(recovery): preserve failed run 51844506530 without duplicate")
        print("RECOVERY_ARCHIVED_VERIFIED_REPORT_NO_CAMPAIGN_MUTATION")

if __name__=="__main__":
    recover()
