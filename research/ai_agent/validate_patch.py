"""Stage model diff without credentials and emit digest for separated publisher."""
import hashlib
import json
from pathlib import Path
from publish_proposal import stage_patch
from patch_proposal import validate,TARGETS

def main():
    proposal=json.loads(Path("proposal/patch-proposal.json").read_text())
    obj=validate(proposal,set(TARGETS.values()))
    if obj["action"]!="propose_patch":
        raise ValueError("No patch to validate")
    target=obj["target_file"]
    updated=stage_patch(Path(target).read_text(),target,obj["unified_diff"])
    Path(target).write_text(updated)
    Path("validation").mkdir(exist_ok=True)
    Path("validation/validated-source-sha256.txt").write_text(
        hashlib.sha256(updated.encode()).hexdigest()+"\n")
    print("Staged one research-only source patch for isolated regression testing")

if __name__=="__main__":
    main()
