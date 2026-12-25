"""Bounded direct research CI repair to ea-ci; no PR and never main/EA."""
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
    # Never let model patches add executable import-time statements.
    old_top=ast.parse(source).body
    new_top=ast.parse(updated).body
    def executable_at_import(node):
        return not isinstance(node,(ast.Import,ast.ImportFrom,ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Assign,ast.AnnAssign,ast.Expr))
    if any(executable_at_import(n) for n in new_top):
        raise ValueError("unsupported module top-level statement")
    if len(new_top)>len(old_top)+20:
        raise ValueError("excessive module-level changes")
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
    sha=os.environ.get("APPROVED_SOURCE_SHA") or os.environ["GITHUB_SHA"]
    if len(sha)!=40 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError("invalid sha")
    data=json.loads(Path("proposal/patch-proposal.json").read_text())
    item=validate(data,set(TARGETS.values()))
    if item["action"]!="propose_patch":
        print("No proposal to publish")
        return
    target=item["target_file"]
    source=Path(target).read_text()
    updated=stage_patch(source,target,item["unified_diff"])
    # The isolated unprivileged validation job produced an expected source digest.
    import hashlib
    expected=Path("validation/validated-source-sha256.txt").read_text().strip()
    digest=hashlib.sha256(updated.encode()).hexdigest()
    if expected!=digest:
        raise ValueError("validated source digest mismatch")
    current=gh_get("repos/ayabenz/mt5/git/ref/heads/ea-ci")["object"]["sha"]
    if current!=sha:
        raise ValueError("ea-ci moved; regenerate and revalidate proposal")
    base_tree=gh_get("repos/ayabenz/mt5/git/commits/"+sha)["tree"]["sha"]
    tree=gh("POST","repos/ayabenz/mt5/git/trees",
       {"base_tree":base_tree,"tree":[
         {"path":target,"mode":"100644","type":"blob","content":updated}]})
    commit=gh("POST","repos/ayabenz/mt5/git/commits",
              {"message":"fix(research-ci): validated bounded AI repair (run "+run_id+")",
               "tree":tree["sha"],"parents":[sha]})
    # GitHub updates are non-force; fail on races or protected branch policy.
    gh("PATCH","repos/ayabenz/mt5/git/refs/heads/ea-ci",
       {"sha":commit["sha"],"force":False})
    print("Validated research-only patch committed to ea-ci:",commit["sha"])

if __name__=="__main__":
    publish()
