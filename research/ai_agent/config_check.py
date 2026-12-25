"""Safe configuration probe: report only state, never credential values."""
import json
import os
from pathlib import Path

def classify(value, key):
    normalized = value.strip().lower()
    state = ("missing" if not normalized else
             "enabled" if normalized == "true" else
             "disabled" if normalized == "false" else "invalid")
    return {"activation":state,"api_key_present":bool(key.strip()),
            "ready":state=="enabled" and bool(key.strip())}

def main():
    result = classify(os.environ.get("AI_ENABLED",""),os.environ.get("AI_API_KEY",""))
    path=Path("agent-output/config-audit.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(result,indent=2))
    print("Activation state:",result["activation"])
    print("API key present:",result["api_key_present"])
    with open(os.environ["GITHUB_OUTPUT"],"a") as out:
        out.write("ready="+str(result["ready"]).lower()+"\n")
    if result["activation"] == "invalid" or (result["activation"] == "enabled" and not result["api_key_present"]):
        raise SystemExit("Configuration invalid; endpoint not called")
    if result["activation"] == "missing":
        print("AI_ENABLED not visible: verify repository Actions variable scope")

if __name__=="__main__":
    main()
