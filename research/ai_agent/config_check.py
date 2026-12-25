"""Safe configuration probe: report only state, never credential values."""
import json
import os
from pathlib import Path
from ai_provider import chat_endpoint,ai_model

def classify(value, key, endpoint="", model=""):
    normalized = value.strip().lower()
    state = ("missing" if not normalized else
             "enabled" if normalized == "true" else
             "disabled" if normalized == "false" else "invalid")
    endpoint_valid=False
    model_valid=False
    try:
        chat_endpoint(endpoint)
        endpoint_valid=True
    except (ValueError,TypeError):
        pass
    try:
        ai_model(model)
        model_valid=True
    except (ValueError,TypeError):
        pass
    return {"activation":state,"api_key_present":bool(key.strip()),
            "endpoint_configured":endpoint_valid,"model_configured":model_valid,
            "ready":state=="enabled" and bool(key.strip()) and endpoint_valid and model_valid}

def main():
    result = classify(os.environ.get("AI_ENABLED",""),os.environ.get("QUOTUM_API_KEY",""),
                      os.environ.get("QUOTUM_API_ENDPOINT",""),os.environ.get("QUOTUM_API_MODEL",""))
    path=Path("agent-output/config-audit.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(result,indent=2))
    print("Activation state:",result["activation"])
    print("API key present:",result["api_key_present"])
    print("Endpoint configured:",result["endpoint_configured"])
    print("Model configured:",result["model_configured"])
    with open(os.environ["GITHUB_OUTPUT"],"a") as out:
        out.write("ready="+str(result["ready"]).lower()+"\n")
    if result["activation"] == "invalid" or (result["activation"] == "enabled" and not result["ready"]):
        raise SystemExit("Configuration invalid; endpoint not called")
    if result["activation"] == "missing":
        print("AI_ENABLED not visible: verify repository Actions variable scope")

if __name__=="__main__":
    main()
