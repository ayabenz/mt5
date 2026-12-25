#!/usr/bin/env python3
"""AI-driven strategy architect with a finite deterministic fallback.

Never executes model text. Every proposal passes strict strategy_lab.validate.
"""
import base64
import hashlib
import json
import os
import random
import subprocess
import sys
import urllib.request
import urllib.error
from pathlib import Path
from strategy_lab import validate,candidate_id,MAX_EXPERIMENTS
from api_resilience import active_cooldown,safe_retry_after,retry_wait,classify_http

REPO="repos/ayabenz/mt5"
BASE="https://api.apisfreellm.com/v1/chat/completions"
DEFAULT={"entry":"trend_pullback","rsi_floor_buy":52,"rsi_ceiling_buy":70,
         "rsi_floor_sell":30,"rsi_ceiling_sell":48,
         "min_body":0.0,"min_relative_volume":0.0,"min_trend_atr":0.0}

def gh(path):
    return json.loads(subprocess.check_output(["gh","api",path],timeout=30))

def prior_experiments():
    path=REPO+"/contents/research/strategy_experiments_risk2_dailydd5?ref=ea-ci"
    task=subprocess.run(["gh","api",path],capture_output=True,text=True,timeout=30)
    if task.returncode:
        if "404" in task.stderr or "Not Found" in task.stderr:return []
        raise RuntimeError("Cannot inspect prior experiment index")
    files=json.loads(task.stdout)
    if not isinstance(files,list):raise ValueError("Unexpected experiment path")
    if len(files)>MAX_EXPERIMENTS:raise ValueError("Experiment budget exceeded")
    seen=set()
    history=[]
    for file in files:
        if file["type"]!="file" or not file["name"].startswith("experiment_") or not file["name"].endswith(".json"):
            raise ValueError("Unexpected experiment artifact")
        raw=gh(REPO+"/contents/"+file["path"]+"?ref=ea-ci")
        payload=json.loads(base64.b64decode(raw["content"]))
        x=validate(payload["candidate"])
        identity=candidate_id(x)
        if identity in seen or file["name"]!="experiment_"+identity+".json":
            raise ValueError("Historical experiment identity mismatch")
        seen.add(identity)
        performance=payload["candidate_result"]
        history.append({"candidate":x,"candidate_id":identity,
            "trades":performance.get("trades"),"profit_factor":performance.get("profit_factor"),
            "max_drawdown":performance.get("max_equity_drawdown_estimate"),
            "net_pnl":performance.get("net_closed_pnl_idr")})
    return history

def generate_options():
    """Large typed hypothesis space, not a hard-coded finite list of three studies."""
    for entry in ("trend_pullback","trend_breakout"):
        for low_buy,high_buy,low_sell,high_sell in ((52,70,30,48),(54,68,32,46),(56,72,28,44)):
            for body in (0.0,0.4,0.6):
                for volume in (0.0,1.0,1.2):
                    for trend in (0.0,0.1,0.25):
                        x={"entry":entry,"rsi_floor_buy":low_buy,"rsi_ceiling_buy":high_buy,
                           "rsi_floor_sell":low_sell,"rsi_ceiling_sell":high_sell,
                           "min_body":body,"min_relative_volume":volume,"min_trend_atr":trend}
                        yield validate(x)

def fallback(history):
    used={x["candidate_id"] for x in history}
    options=list(generate_options())
    random.Random(20261225).shuffle(options)
    if not history:
        first=validate(DEFAULT)
        return first,"Deterministic initial control near original EMA20/50 RSI14 pullback"
    for x in options:
        if candidate_id(x) not in used:
            return x,"Deterministic bounded candidate after AI outage; training-only"
    raise ValueError("No candidates left")

def propose_with_ai(history,key):
    import time
    from api_resilience import MAX_ATTEMPTS
    prior=[{"candidate":x["candidate"],"pf":x["profit_factor"],
            "trades":x["trades"],"dd":x["max_drawdown"]} for x in history[-8:]]
    system=("Act as quantitative strategy developer. Return EXACTLY JSON object "
      "{\"candidate\":{entry,rsi_floor_buy,rsi_ceiling_buy,rsi_floor_sell,"
      "rsi_ceiling_sell,min_body,min_relative_volume,min_trend_atr},"
      "\"hypothesis\":\"...\",\"reason\":\"...\"}. "
      "One new falsifiable TRAINING ONLY XAUUSD candidate. No source code. "
      "Entries trend_pullback or trend_breakout; RSI buy floor 50-60 and ceiling 61-75, "
      "sell floor 25-49 and ceiling up to 50; min_body 0,0.4,0.6; "
      "min_relative_volume 0,1,1.2; min_trend_atr 0,0.1,0.25. "
      "All risk parameters immutable. Use previous results to avoid repeats. "
      "Do not request validation or holdout or claim profit.")
    payload={"model":"free-ai","messages":[{"role":"system","content":system},
             {"role":"user","content":json.dumps({"prior":prior,
                     "next_number":len(history)+1,
                     "training":"2023-01 to 2025-04",
                     "goal":"hypothesis, not profit guarantee"})}],
             "max_tokens":600}
    req=urllib.request.Request(BASE,data=json.dumps(payload).encode(),
        headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
    opener=urllib.request.build_opener()
    for attempt in range(1,MAX_ATTEMPTS+1):
        category="other"; retry_after=None
        try:
            with opener.open(req,timeout=65) as response:
                body=response.read(8193)
            if len(body)>8192:raise ValueError("Oversized AI response")
            text=json.loads(body)["choices"][0]["message"]["content"]
            if not isinstance(text,str) or key in text:raise ValueError("Unsafe content")
            obj=json.loads(text)
            if set(obj)!={"candidate","hypothesis","reason"}:raise ValueError("Unexpected proposal")
            c=validate(obj["candidate"])
            if any(type(obj[x]) is not str or not 5<=len(obj[x])<=400
                   for x in ("hypothesis","reason")):raise ValueError("Invalid hypothesis")
            return c,obj["hypothesis"],"ai"
        except urllib.error.HTTPError as exc:
            category=classify_http(exc.code)
            retry_after=safe_retry_after(exc.headers.get("Retry-After") if exc.headers else None)
        except (urllib.error.URLError,TimeoutError,OSError):
            category="network"
        except (ValueError,KeyError,TypeError,IndexError):
            category="invalid_response"
        wait=retry_wait(category,attempt,retry_after)
        if wait is None:
            print("AI hypothesis rejected; safe fallback category:",category)
            return None
        time.sleep(wait)
    return None

def main():
    Path("strategy-output").mkdir(exist_ok=True)
    history=prior_experiments()
    if len(history)>=MAX_EXPERIMENTS:
        print("Experiment budget exhausted:",len(history))
        return
    key=os.environ.get("AI_API_KEY","")
    proposal=None
    if key:
        # Reuse the model circuit breaker state from the persistent research journal.
        try:
            from memory import load_records
            cooldown=active_cooldown(load_records())
        except (RuntimeError,subprocess.CalledProcessError):
            cooldown={"category":"unknown"}
        if cooldown is None: proposal=propose_with_ai(history,key)
    if proposal:
        candidate,hypothesis,origin=proposal
        if candidate_id(candidate) in {x["candidate_id"] for x in history}:
            print("AI proposed duplicate; choosing safe unexplored candidate")
            proposal=None
    if proposal is None:
        candidate,hypothesis=fallback(history)
        origin="bounded_fallback"
    plan={"schema_version":1,"candidate":candidate,"candidate_id":candidate_id(candidate),
          "hypothesis":hypothesis,"origin":origin,"experiment_sequence":len(history)+1,
          "experiment_budget":MAX_EXPERIMENTS,"strategy_approved":False,
          "training_only":True}
    Path("strategy-output/plan.json").write_text(json.dumps(plan,indent=2,sort_keys=True)+"\n")
    print("STRATEGY_PLAN",plan["candidate_id"],origin,plan["experiment_sequence"],"/",MAX_EXPERIMENTS)

if __name__=="__main__":
    main()
