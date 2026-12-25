"""Bounded research planner. Model output is data, never executable code."""
import json
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path
from memory import build_context, OUTPUT_TOKENS, current_evidence
from scope_guard import validate_scope, safe_report

BASE = "https://api.apisfreellm.com/v1"
MODEL = "free-ai"
ALLOWED = {"dukascopy-v3-training.yml", "dukascopy-training-ablation.yml",
           "dukascopy-trade-tick-reconciliation.yml"}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def decide(raw, runs):
    obj = json.loads(raw)
    if not isinstance(obj, dict) or set(obj) != {"action","run_id","diagnosis","hypothesis","next_test"}:
        raise ValueError("Invalid decision schema")
    if obj["action"] not in ("report", "retry_failed"):
        raise ValueError("Invalid action")
    for field in ("diagnosis","hypothesis","next_test"):
        if not isinstance(obj[field], str) or not 1 <= len(obj[field]) <= 1500:
            raise ValueError("Invalid text field")
    if obj["action"] == "report":
        if obj["run_id"] is not None:
            raise ValueError("Report must not select run")
    else:
        if type(obj["run_id"]) is not int:
            raise ValueError("Invalid run ID")
        match = next((r for r in runs if r["id"] == obj["run_id"]), None)
        if not match or match["workflow"] not in ALLOWED or match["conclusion"] != "failure" or match["attempt"] != 1:
            raise ValueError("Retry outside policy")
        if any(r["workflow"] == match["workflow"] and r["id"] > match["id"] for r in runs):
            raise ValueError("Newer run exists")
    return obj

def call_model(evidence, key, records):
    system, context = build_context(evidence, records)
    payload = {"model": MODEL, "messages": [{"role":"system","content":system},
               {"role":"user","content":json.dumps(context, allow_nan=False)}],
               "max_tokens": OUTPUT_TOKENS}
    req = urllib.request.Request(BASE + "/chat/completions",
        data=json.dumps(payload).encode(), headers={"Authorization":"Bearer "+key,
        "Content-Type":"application/json"}, method="POST")
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=90) as response:
            body = response.read(262145)
        if len(body) > 262144:
            raise ValueError("Oversized response")
        raw = json.loads(body)["choices"][0]["message"]["content"]
        if not isinstance(raw, str) or key in raw:
            raise ValueError("Unsafe response")
        return raw
    except urllib.error.HTTPError as exc:
        raise RuntimeError("Endpoint HTTP status "+str(exc.code)) from None
    except Exception:
        raise RuntimeError("Endpoint transport or response error") from None

def main():
    key = os.environ.get("AI_API_KEY", "")
    if not key:
        print("AI_API_KEY missing; endpoint not tested")
        return 2
    evidence = current_evidence()
    try:
        records = json.loads(Path("agent-output/journal-history.json").read_text())
        decision = decide(call_model(evidence, key, records), evidence["runs"])
    except (ValueError, RuntimeError) as exc:
        print("Agent rejected response:", str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__)
        return 1
    accepted, reason = validate_scope(decision, evidence)
    Path("agent-output/scope-audit.json").write_text(json.dumps({"model_proposal_accepted":accepted,"reason":reason,"proposed_action":decision["action"]},indent=2))
    if not accepted:
        decision = safe_report(evidence, reason)
    Path("agent-output/decision.json").write_text(json.dumps(decision, indent=2))
    print("Agent decision validated; see artifact")
    return 0

if __name__ == "__main__":
    sys.exit(main())
