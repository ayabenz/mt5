"""Bounded research planner. Model output is data, never executable code."""
import json
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path
from memory import build_context, OUTPUT_TOKENS, current_evidence
from scope_guard import validate_scope, safe_report

from ai_provider import settings,NoRedirect
ALLOWED = {"dukascopy-v3-training.yml", "dukascopy-training-ablation.yml",
           "dukascopy-trade-tick-reconciliation.yml"}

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
    """Attempt at most three bounded requests, with no secret-bearing diagnostics."""
    import time
    from api_resilience import (MAX_ATTEMPTS,retry_wait,safe_retry_after,
                                classify_http,audit)
    endpoint,model,_ = settings()
    system, context = build_context(evidence, records)
    payload = {"model": model, "messages": [{"role":"system","content":system},
               {"role":"user","content":json.dumps(context, allow_nan=False)}],
               "max_tokens": OUTPUT_TOKENS}
    req = urllib.request.Request(endpoint,
        data=json.dumps(payload).encode(), headers={"Authorization":"Bearer "+key,
        "Content-Type":"application/json"}, method="POST")
    opener=urllib.request.build_opener(NoRedirect())
    for attempt in range(1,MAX_ATTEMPTS+1):
        category="other"
        retry_after=None
        try:
            with opener.open(req, timeout=75) as response:
                body=response.read(262145)
            if len(body)>262144:
                category="invalid_response"
                raise ValueError("Oversized response")
            raw=json.loads(body)["choices"][0]["message"]["content"]
            if not isinstance(raw,str) or key in raw:
                category="invalid_response"
                raise ValueError("Unsafe response")
            return raw,audit("success",attempts=attempt)
        except urllib.error.HTTPError as exc:
            category=classify_http(exc.code)
            retry_after=safe_retry_after(exc.headers.get("Retry-After") if exc.headers else None)
        except (urllib.error.URLError,TimeoutError,OSError):
            category="network"
        except (ValueError,TypeError,KeyError,IndexError):
            category="invalid_response"
        wait=retry_wait(category,attempt,retry_after)
        if wait is not None:
            time.sleep(wait)
            continue
        return None,audit("unavailable",category=category,attempts=attempt,
                          retry_after=retry_after)
    raise AssertionError("Unreachable retry state")

def main():
    from api_resilience import active_cooldown,audit
    out=Path("agent-output")
    out.mkdir(exist_ok=True)
    health=out/"api-health.json"
    key=os.environ.get("NVIDIA_API_KEY","")
    if not key:
        health.write_text(json.dumps(audit("unavailable","auth"),indent=2))
        print("AI endpoint unavailable: key not configured")
        return 2
    evidence=current_evidence()
    try:
        records=json.loads((out/"journal-history.json").read_text())
        provider_records=[r for r in records
            if (r.get("api_health") or {}).get("provider")=="nvidia"]
        pending=active_cooldown(provider_records)
        if pending:
            health.write_text(json.dumps({"status":"cooldown_skipped","category":pending["category"],
                "cooldown_until":pending["cooldown_until"],"attempts":0,
                "secret_exposed":False},indent=2))
            print("AI circuit breaker open; deterministic training studies remain eligible")
            return 1
        raw, state=call_model(evidence,key,records)
        state["provider"]="nvidia"
        health.write_text(json.dumps(state,indent=2))
        if raw is None:
            print("AI endpoint temporarily unavailable; fallback study permitted")
            return 1
        decision=decide(raw,evidence["runs"])
    except (ValueError,RuntimeError) as exc:
        print("Agent decision rejected:",type(exc).__name__)
        if not health.exists():
            health.write_text(json.dumps(audit("unavailable","invalid_response"),indent=2))
        return 1
    accepted, reason=validate_scope(decision,evidence)
    (out/"scope-audit.json").write_text(json.dumps({
        "model_proposal_accepted":accepted,"reason":reason,
        "proposed_action":decision["action"]},indent=2))
    if not accepted:
        decision=safe_report(evidence,reason)
    (out/"decision.json").write_text(json.dumps(decision,indent=2))
    print("Agent decision validated; see artifact")
    return 0

if __name__=="__main__":
    sys.exit(main())
