"""Read-only inventory of completed, immutable autonomous studies on ea-ci."""
import json
import subprocess
from pathlib import Path
from autonomous_study import CATALOG,stable_id

def existing_studies(source_run):
    observed=[]
    for study in CATALOG:
        sid=stable_id(source_run,study)
        path="research/agent_studies/study_"+sid+".json"
        request="repos/ayabenz/mt5/contents/"+path+"?ref=ea-ci"
        result=subprocess.run(["gh","api",request],text=True,capture_output=True,timeout=30)
        if result.returncode==0:
            row=json.loads(result.stdout)
            if row.get("path")!=path or row.get("type")!="file":
                raise ValueError("Invalid registered study")
            observed.append(sid)
        elif "404" not in result.stderr and "Not Found" not in result.stderr:
            raise RuntimeError("Could not inspect existing study state")
    return observed

def main():
    evidence=json.loads(Path("agent-output/evidence.json").read_text())
    valid=[r for r in evidence.get("runs",[])
           if r["workflow"]=="dukascopy-v3-training.yml" and r["conclusion"]=="success"]
    if not valid:
        print("No successful training evidence; no action")
        return
    source=max(x["id"] for x in valid)
    out=Path("agent-output")
    out.mkdir(exist_ok=True)
    (out/"study-index.json").write_text(json.dumps({
        "source_run_id":source,"existing":existing_studies(source)},indent=2))
    print("Study inventory checked:",source)

if __name__=="__main__":main()
