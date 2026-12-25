"""Stage a generated diff in an isolated DRAFT PR, never merge or execute model code."""
import ast
import json
import os
import subprocess
import tempfile
from pathlib import Path
from patch_proposal import validate, TARGETS

DENIED_NEW_IMPORTS={"os","sys","subprocess","socket","requests","urllib","http",
                    "importlib","ctypes","pickle","multiprocessing","shutil"}

def imports(source):
    tree=ast.parse(source)
    found=set()
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            found.update(a.name.split(".")[0] for a in node.names)
        if isinstance(node,ast.ImportFrom) and node.module:
            found.add(node.module.split(".")[0])
    return found

def stage_patch(source,target,diff):
    """Pure staging: operate on a temporary file, never repo sources."""
    if target not in set(TARGETS.values()):
        raise ValueError("out-of-scope source")
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/target
        path.parent.mkdir(parents=True)
        path.write_text(source)
        for flags in (["--check"], []):
            cmd=["git","apply","--no-index",*flags,"-"]
            proc=subprocess.run(cmd,cwd=tmp,input=diff.encode(),capture_output=True,
                                timeout=15,check=False)
            if proc.returncode:
                raise ValueError("proposal patch is not applicable")
        updated=path.read_text()
    if source==updated or len(updated.encode())>200_000:
        raise ValueError("empty or oversized source edit")
    before=imports(source)
    after=imports(updated)
    if (after-before)&DENIED_NEW_IMPORTS:
        raise ValueError("new privileged import")
    return updated

def gh(method,endpoint,payload):
    return json.loads(subprocess.check_output(
        ["gh","api","--method",method,endpoint,"--input","-"],
        input=json.dumps(payload).encode(),stderr=subprocess.DEVNULL,timeout=45))

def gh_get(endpoint):
    return json.loads(subprocess.check_output(["gh","api",endpoint],
               stderr=subprocess.DEVNULL,timeout=45))

def publish():
    run_id=os.environ["GITHUB_RUN_ID"]
    if not run_id.isdecimal(): raise ValueError("invalid run id")
    sha=os.environ["GITHUB_SHA"]
    if len(sha)!=64 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError("invalid sha")
    data=json.loads(Path("proposal/patch-proposal.json").read_text())
    item=validate(data,set(TARGETS.values()))
    if item["action"]!="propose_patch":
        print("No proposal to publish")
        return
    target=item["target_file"]
    source=Path(target).read_text()
    updated=stage_patch(source,target,item["unified_diff"])
    branch=f"ai-proposal/{run_id}"
    doc=f"docs/ai-proposals/{run_id}.md"
    markdown=("# AI-generated research CI repair — unmerged draft\n\n"
      "Source run: "+run_id+"\n"
      "Pinned source commit: "+sha+"\n"
      "Affected file: `"+target+"`\n\n"
      "Diagnosis (model-generated; verify): "+item["diagnosis"]+"\n\n"
      "Validation plan: "+item["test_plan"]+"\n\n"
      "## Unified diff\n\n```diff\n"+item["unified_diff"]+"\n```\n\n"
      "Controller checked exact allowlisted path, diff application, Python syntax and new imports. "
      "Model-generated code was not executed. **Do not merge without review and independent tests.**\n")
    current=gh_get("repos/ayabenz/mt5/git/ref/heads/ea-ci")["object"]["sha"]
    if current!=sha:
        raise ValueError("development branch moved; proposal must be regenerated")
    base_tree=gh_get("repos/ayabenz/mt5/git/commits/"+sha)["tree"]["sha"]
    tree=gh("POST","repos/ayabenz/mt5/git/trees",
       {"base_tree":base_tree,"tree":[
         {"path":target,"mode":"100644","type":"blob","content":updated},
         {"path":doc,"mode":"100644","type":"blob","content":markdown}]})
    commit=gh("POST","repos/ayabenz/mt5/git/commits",
              {"message":"chore: stage AI repair for review","tree":tree["sha"],"parents":[sha]})
    gh("POST","repos/ayabenz/mt5/git/refs",
       {"ref":"refs/heads/"+branch,"sha":commit["sha"]})
    pr=gh("POST","repos/ayabenz/mt5/pulls",
       {"title":"[AI draft] Review repair from run "+run_id,
        "head":branch,"base":"ea-ci","draft":True,
        "body":"**Human review required.** Model-suggested change to allowlisted Python research file, staged in an isolated branch. Syntax and patch application checked but generated code NOT executed or backtested. No merge, EA or live trading action."})
    print("Created draft review PR:",pr.get("html_url","unknown"))

if __name__=="__main__":
    publish()
