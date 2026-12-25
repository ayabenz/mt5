"""Publish AI diff as a draft PR document only; never apply code or alter ea-ci."""
import base64
import json
import os
import subprocess
from pathlib import Path
from patch_proposal import validate, TARGETS

def gh(method,endpoint,payload):
    return json.loads(subprocess.check_output(
        ["gh","api","--method",method,endpoint,"--input","-"],
        input=json.dumps(payload).encode(),stderr=subprocess.DEVNULL,timeout=45))

def publish():
    run_id=os.environ["GITHUB_RUN_ID"]
    if not run_id.isdecimal():
        raise ValueError("invalid run id")
    sha=os.environ["GITHUB_SHA"]
    if len(sha)!=64 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError("invalid sha")
    original=json.loads(Path("proposal/patch-proposal.json").read_text())
    validated=validate(original,set(TARGETS.values()))
    if validated["action"]!="propose_patch":
        print("No proposal to publish")
        return
    # This is a REVIEW DOCUMENT; the patch is never applied to the repository.
    path=f"docs/ai-proposals/{run_id}.md"
    markdown=("# AI-generated CI repair proposal (unapplied)\n\n"
      "Source run: "+run_id+"\n"
      "Source commit: "+sha+"\n"
      "Affected file: `"+validated["target_file"]+"`\n\n"
      "Model diagnosis (unverified): "+validated["diagnosis"]+"\n\n"
      "Test plan: "+validated["test_plan"]+"\n\n"
      "## Proposed unified diff (NOT applied)\n\n"
      "```diff\n"+validated["unified_diff"]+"\n```\n\n"
      "**Review required.** No source modification, execution or live trading.\n")
    branch=f"ai-proposal/{run_id}"
    gh("POST","repos/ayabenz/mt5/git/refs",
       {"ref":"refs/heads/"+branch,"sha":sha})
    gh("PUT","repos/ayabenz/mt5/contents/"+path,
       {"message":"docs: stage AI CI patch proposal for review","branch":branch,
        "content":base64.b64encode(markdown.encode()).decode()})
    pr=gh("POST","repos/ayabenz/mt5/pulls",
       {"title":"[AI proposal] Review CI diagnostics from run "+run_id,
        "head":branch,"base":"ea-ci","draft":True,
        "body":"AI-generated *unapplied* diff for human review. No source edits or trading changes. See "+path+"."})
    print("Draft PR:",pr.get("html_url","unknown"))

if __name__=="__main__":
    publish()
