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
    if raw.get("type")!="file" or not raw.get("sha"):
        raise ValueError("Unexpected tracked dashboard file")
    # GitHub Contents API omits base64 payloads for files >1 MiB and
    # returns encoding=none. The Git Blob API supports larger files.
    # Still validate the destination path, object SHA and response shape.
    if raw.get("encoding")=="base64":
        encoded=raw.get("content")
        if not isinstance(encoded,str):
            raise ValueError("Missing dashboard content")
    elif raw.get("encoding")=="none" and isinstance(raw.get("size"),int) and raw["size"]<=20_000_000:
        blob=gh("GET",REPO+"/git/blobs/"+raw["sha"])
        if (blob.get("sha")!=raw["sha"] or blob.get("encoding")!="base64"
            or not isinstance(blob.get("content"),str)):
            raise ValueError("Invalid large dashboard blob")
        encoded=blob["content"]
    else:
        raise ValueError("Unsupported dashboard content encoding or file size")
    try:
        content=base64.b64decode(encoded,validate=False)
    except (ValueError,base64.binascii.Error) as exc:
        raise ValueError("Invalid dashboard base64 content") from exc
    if isinstance(raw.get("size"),int) and len(content)!=raw["size"]:
        raise ValueError("Dashboard content size mismatch")
    return raw["sha"],content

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
