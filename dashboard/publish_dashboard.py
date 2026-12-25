#!/usr/bin/env python3
"""Publish only the two generated dashboard files via GitHub Contents API.

Compatible with SHA-256 repositories where git checkout/fetch fails.
No force update, no model credentials, and no unrelated file changes.
"""
import base64
import json
import subprocess
from pathlib import Path

REPO="repos/ayabenz/mt5"
ALLOW=("dashboard/README.md","dashboard/snapshot.json")

def gh(method,path,data=None):
    args=["gh","api","--method",method,path]
    if data is not None:args.extend(["--input","-"])
    raw=subprocess.check_output(args,input=json.dumps(data).encode() if data is not None else None,timeout=45)
    return json.loads(raw) if raw else {}

def current_file(path):
    proc=subprocess.run(["gh","api","--method","GET",REPO+"/contents/"+path+"?ref=main"],
                        capture_output=True,text=True,timeout=45)
    if proc.returncode:
        if "HTTP 404" in proc.stderr or "Not Found" in proc.stderr:
            return None,None
        raise RuntimeError("Cannot read dashboard destination: API unavailable")
    raw=json.loads(proc.stdout)
    if raw.get("type")!="file" or not raw.get("sha") or raw.get("encoding")!="base64":
        raise ValueError("Unexpected tracked dashboard file")
    return raw["sha"],base64.b64decode(raw["content"])

def publish():
    for path in ALLOW:
        desired=Path(path).read_bytes()
        sha,original=current_file(path)
        if desired==original:
            print("DASHBOARD_UNCHANGED",path)
            continue
        payload={
            "branch":"main",
            "message":"docs(dashboard): refresh "+path.rsplit("/",1)[-1]+" from GitHub evidence",
            "content":base64.b64encode(desired).decode()}
        if sha is not None:
            payload["sha"]=sha
        gh("PUT",REPO+"/contents/"+path,payload)
        print("DASHBOARD_UPDATED",path)

if __name__=="__main__":
    publish()
