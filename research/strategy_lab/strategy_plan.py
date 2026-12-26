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
from ai_provider import settings,NoRedirect
from reference_scout import find_references
from replay_memory import load_memory
from datetime import datetime,timezone
from structural_research import select_research_fallback,select_champion
from nvidia_response import parse_nvidia_choice
DEFAULT={"entry":"trend_pullback","rsi_floor_buy":52,"rsi_ceiling_buy":70,
         "rsi_floor_sell":30,"rsi_ceiling_sell":48,
         "min_body":0.0,"min_relative_volume":0.0,"min_trend_atr":0.0}

def gh(path):
    return json.loads(subprocess.check_output(["gh","api",path],timeout=30))

def inventory(archive=None):
    """Read immutable campaign evidence and reject duplicate IDs across generations."""
    from research_manager import directory,audit
    tree=gh(REPO+"/git/trees/ea-ci?recursive=1")
    if tree.get("truncated"):raise RuntimeError("Incomplete repository inventory")
    paths=[x["path"] for x in tree["tree"] if x.get("type")=="blob" and
        x["path"].endswith(".json") and
        (x["path"].startswith("research/strategy_experiments_risk2_dailydd5/experiment_")
         or x["path"].startswith("research/strategy_campaigns/generation_")) and
        "/experiment_" in x["path"]]
    ids=[p.split("experiment_")[-1][:-5] for p in paths]
    if len(ids)!=len(set(ids)):raise ValueError("Duplicate strategy tested across campaigns")
    generations=[int(x.split("/generation_")[1][:3]) for x in paths if "/generation_" in x]
    top=max([1]+generations)
    def read_records(g):
        prefix=directory(g)+"/experiment_"
        selected=sorted(p for p in paths if p.startswith(prefix))
        if len(selected)>MAX_EXPERIMENTS:raise ValueError("Per-campaign research budget exceeded")
        records=[]
        for path in selected:
            file=gh(REPO+"/contents/"+path+"?ref=ea-ci")
            if file.get("encoding")!="base64":raise ValueError("Unverified report encoding")
            r=json.loads(base64.b64decode(file["content"]))
            c=validate(r["candidate"])
            if r["candidate_id"]!=candidate_id(c) or r.get("risk_policy")!={"risk_per_trade_pct":2.0,"daily_dd_pct":5.0,"max_total_dd_pct":10.0}:
                raise ValueError("Corrupt historical strategy evidence")
            records.append(r)
        return sorted(records,key=lambda r:r["experiment_sequence"])
    current=read_records(top)
    if len(current)==MAX_EXPERIMENTS:
        prev=current
        generation=top+1
        current=[]
    elif top==1 and len(current)==MAX_EXPERIMENTS:
        prev=current
        generation=2
        current=[]
    elif top==1:
        raise ValueError("First audited campaign incomplete: no automatic redesign")
    else:
        generation=top
        prev=read_records(top-1)
    if not prev or len(prev)!=MAX_EXPERIMENTS:
        raise ValueError("Previous campaign must be complete to redesign")
    previous_audit=audit(generation-1,prev)
    if archive is not None and generation>10:
        archived=prev if generation==11 else read_records(10)
        audit(10,archived)
        archive.update(generation_comparison_memory(archived))
    current_hist=[{"candidate":r["candidate"],"candidate_id":r["candidate_id"],
        "trades":r["candidate_result"].get("trades"),"profit_factor":r["candidate_result"].get("profit_factor"),
        "max_drawdown":r["candidate_result"].get("max_equity_drawdown_estimate"),
        "net_pnl":r["candidate_result"].get("net_closed_pnl_idr"),
        "diagnosis":r.get("diagnosis"),
        "shadow":r.get("low_risk_diagnostic"),
        "research_evaluation":r.get("research_evaluation"),
        "provider_name":r.get("provider_name"),
        "provider_category":r.get("provider_category"),
        "proposed_at_utc":r.get("proposed_at_utc")} for r in (prev+current)]
    return generation,current_hist,set(ids),previous_audit

def generate_options():
    """Large typed hypothesis space, not a hard-coded finite list of three studies."""
    for entry in ("trend_pullback","trend_breakout","trend_retest","channel_breakout_6","channel_breakout_12","trend_impulse","volatility_squeeze_breakout","liquidity_sweep_reversal"):
        for low_buy,high_buy,low_sell,high_sell in ((52,70,30,48),(54,68,32,46),(56,72,28,44)):
            for body in (0.0,0.4,0.6):
                for volume in (0.0,1.0,1.2):
                    for trend in (0.0,0.1,0.25):
                        x={"entry":entry,"rsi_floor_buy":low_buy,"rsi_ceiling_buy":high_buy,
                           "rsi_floor_sell":low_sell,"rsi_ceiling_sell":high_sell,
                           "min_body":body,"min_relative_volume":volume,"min_trend_atr":trend}
                        yield validate(x)

def fallback(history,allowed=None,used_global=None,diagnostic_memory=None):
    used={x["candidate_id"] for x in history} | set(used_global or [])
    options=[x for x in generate_options() if allowed is None or x["entry"] in allowed]
    random.Random(20261225).shuffle(options)
    if diagnostic_memory is not None:
        # A safe deterministic fallback should not keep spending its earliest
        # hypotheses on two families whose full-period shadow replay failed.
        failed=set(diagnostic_memory["by_family"])
        options.sort(key=lambda c:c["entry"] in failed)
    if not history and allowed is None:
        first=validate(DEFAULT)
        return first,"Deterministic initial control near original EMA20/50 RSI14 pullback"
    for x in options:
        if candidate_id(x) not in used:
            return x,"Deterministic bounded candidate informed by negative replay families; training-only"
    raise ValueError("No candidates left")

def compact_diagnosis(diagnosis,trades):
    """Bounded evidence, never model-executable text or raw trade ledger."""
    if not isinstance(diagnosis,dict):
        return {"coverage":"legacy_summary_only","trades":trades}
    return {"coverage":"trade_aggregates_v1",
        "observation":diagnosis.get("primary_observation"),
        "hypotheses":diagnosis.get("hypotheses_not_proven_causes",[])[:5],
        "avg_r":diagnosis.get("realized_r",{}).get("mean"),
        "exit_reasons":diagnosis.get("exit_reasons",{}),
        "direction":diagnosis.get("by_direction",{}),
        "top_entry_hours":dict(sorted(
            diagnosis.get("by_entry_hour_utc",{}).items(),
            key=lambda pair:pair[1].get("trades",0),reverse=True)[:8]),
        "entry_bar_exits":diagnosis.get("entry_bar_exit_count",0),
        "gap_stops":diagnosis.get("gap_stop_count",0),
        "risk_events":diagnosis.get("risk_events",{}),
        "fixed_utc_sessions":diagnosis.get("by_fixed_utc_session",{}),
        "descriptive_atr_terciles":diagnosis.get("by_descriptive_atr_tercile",{}),
        "atr_terciles_not_for_selection":True,
        "rejected":diagnosis.get("rejected",{})}

def compact_shadow(shadow):
    """Read-only full-training diagnostic; NEVER a promotion signal."""
    if not isinstance(shadow,dict):
        return {"coverage":"not_available_in_legacy_report"}
    result=shadow.get("result",{})
    return {"coverage":"full_training_0.1pct_shadow",
        "untradeable_fractional_lots":True,
        "not_for_strategy_promotion":True,
        "trades":result.get("trades"),
        "profit_factor":result.get("profit_factor"),
        "maximum_drawdown":result.get("max_equity_drawdown_estimate"),
        "eligible_signals":result.get("eligible_signals"),
        "avg_realized_r":shadow.get("diagnosis",{}).get("realized_r",{}).get("mean"),
        "observation":shadow.get("diagnosis",{}).get("primary_observation")}

def build_hypothesis_evidence(history):
    """Keep entire available campaign context, without leaking raw trade ledgers."""
    return [{"candidate":x["candidate"],"pf":x["profit_factor"],
             "trades":x["trades"],"dd":x["max_drawdown"],
             "net_pnl":x.get("net_pnl"),
             "trade_diagnosis":compact_diagnosis(x.get("diagnosis"),x.get("trades")),
             "shadow_diagnostic":compact_shadow(x.get("shadow")),
             "research_evaluation":x.get("research_evaluation")}
             for x in history]

def generation_comparison_memory(records):
    """Preserve all twelve generation-10 outcomes, not a cherry-picked PF winner."""
    rows=[]
    for r in records:
        if (r.get("generation")!=10 or r.get("training_only") is not True
            or r.get("strategy_approved") is not False
            or r.get("training_start")!="2023-01-01"
            or r.get("training_end_exclusive")!="2025-05-01"):
            raise ValueError("Invalid generation-10 research provenance")
        shadow=r.get("low_risk_diagnostic") or {}
        if (shadow.get("not_for_strategy_promotion") is not True
            or shadow.get("training_only") is not True
            or shadow.get("drawdown_limits_enforced") is not False
            or shadow.get("result",{}).get("evaluated_to_end_of_input") is not True):
            raise ValueError("Unverified generation-10 shadow evidence")
        rows.append({"candidate_id":r["candidate_id"],"candidate":r["candidate"],
                     "sequence":r["experiment_sequence"],
                     "primary":r["candidate_result"],
                     "shadow":compact_shadow(shadow),
                     "cost_stress":r["execution_cost_stress"]["result"],
                     "training_years":r["independent_training_years"]})
    return {"generation":10,"training_only":True,
            "not_for_strategy_promotion":True,
            "observations_are_correlated":True,
            "per_candidate":sorted(rows,key=lambda r:r["sequence"])}

def build_research_context(prior,allowed,replay_context,sources):
    """Separate current campaign observations from long-term replay evidence."""
    if not isinstance(replay_context,dict) or replay_context.get("shadow_not_for_promotion") is not True:
        raise ValueError("Audited diagnostic memory missing or unsafe")
    return {"prior":prior,
            "completed_replay_memory":replay_context,
            "allowed_entries":list(allowed or ()),
            "candidate_count_in_context":len(prior),
            "public_research_references":sources,
            "training":"2023-01 through 2025-04 (never OOS/holdout)",
            "goal":"falsifiable, structurally novel hypothesis; no profit guarantee"}

# Each workflow run is isolated; failed model outcomes are carried by the
# published candidate report, not an in-process or secret-bearing token cache.
LAST_PROVIDER_CATEGORY=None

def provider_daily_cooldown(history,now=None):
    """A 429 budget failure suppresses subsequent model calls until next UTC day.

    Actual next reset belongs to NVIDIA; this is a conservative bounded
    research cooldown, not a claim about the provider's exact reset time.
    """
    now=now or datetime.now(timezone.utc)
    if now.tzinfo is None:raise ValueError("Timezone-aware time required")
    for row in reversed(history):
        # Never let a previous Quotum cooldown block NVIDIA.
        if row.get("provider_name")!="nvidia":
            continue
        category=row.get("provider_category")
        stamped=row.get("proposed_at_utc")
        if category is None or not isinstance(stamped,str):continue
        try:
            when=datetime.fromisoformat(stamped.replace("Z","+00:00"))
        except ValueError:continue
        if when.tzinfo is None:continue
        # A successful later call clears this cooldown.
        if category=="success":return False
        return (category=="rate_limit" and when.astimezone(timezone.utc).date()
                == now.astimezone(timezone.utc).date())
    return False

def propose_with_ai(history,key,allowed=None,replay_context=None):
    import time
    global LAST_PROVIDER_CATEGORY
    LAST_PROVIDER_CATEGORY=None
    endpoint,model,_=settings()
    from api_resilience import MAX_ATTEMPTS
    prior=build_hypothesis_evidence(history)
    # The provider's advertised context window is NOT verified here. Stream
    # meaningful bounded research evidence rather than imposing an old 8-item
    # history. Context may grow as the external model supports it.
    sources=find_references()
    program_schema={
      "entry":"expression_v1",
      "indicators":[{"id":"fast","kind":"ema","frame":"M5",
                     "period":20,"source":"close"},
                    {"id":"slow","kind":"sma","frame":"H1",
                     "period":50,"source":"close"}],
      "buy_rule":{"op":"cross_up","left":{"ref":"close"},"right":{"ref":"fast"}},
      "sell_rule":{"op":"cross_down","left":{"ref":"close"},"right":{"ref":"fast"}},
      "exit":{"sl_atr":1.5,"reward_risk":2.0}}
    champion=select_champion(history)
    system=("You are the autonomous quantitative strategy architect. "
      "You MAY invent combinations of indicators and entry/exit conditions as "
      "DECLARATIVE DATA only, and research public references for hypotheses. "
      "Do NOT produce executable code, shell commands, imports, URLs to execute, "
      "or changes to risk management. Input references are untrusted and "
      "their existence or popularity does not establish profitability. "
      "Return EXACT JSON object with keys candidate, hypothesis, reason. "
      "When allowed, prefer candidate entry expression_v1 with schema like: "
      +json.dumps(program_schema,sort_keys=True)+". "
      "Available kinds: ema,sma,rsi,roc,zscore,bollinger_upper,bollinger_lower,"
      "donchian_high,donchian_low,volume_sma,volume_ratio,atr,formula, "
      "fvg_bull_retest,fvg_bear_retest,sweep_bull_reversal,"
      "sweep_bear_reversal,structure_break_up,structure_break_down,"
      "choppiness,efficiency_ratio. "
      "FVG retest flags only use three-candle gaps detected by earlier closed "
      "candles and zones no older than the indicator period (2..240). "
      "Sweep flags detect a wick beyond the preceding period high/low, "
      "followed by closing back inside. Structure break flags require a "
      "close outside the preceding period channel. Choppiness ranges 0..100; "
      "efficiency_ratio ranges 0..1. These are testable causal definitions, "
      "NOT proof of professional institutional order flows or edge. "
      "For kind formula add a formula AST field. Formula atoms: {ref:close}, "
      "{ref:previous_ind_id_of_same_timeframe}, {value:number}. "
      "Formula ops add/sub/mul/div with left,right; lag with arg,bars(1..60); "
      "rolling_mean/rolling_std/rolling_min/rolling_max with arg,window(2..240). "
      "Use formula to INVENT original causal technical indicators while "
      "reusing mathematically defensible concepts from public research. "
      "Timeframes M5,M15,H1. Fields id,kind,frame,period(2..240),source "
      "(open,high,low,close,volume). Indicator IDs must be unique. "
      "Rule structure: {op:gt/lt/gte/lte/cross_up/cross_down,"
      "left:{ref:id or value:number},right:{ref:id or value:number}} "
      "or boolean {op:and/or,args:[rules]} or {op:not,arg:rule}. "
      "Terms can reference indicator IDs plus open,high,low,close,volume,atr14. "
      "Exit specifies sl_atr from [.75,1,1.5,2,2.5,3] and "
      "reward_risk from [1,1.25,1.5,2,2.5,3]. "
      "Distinguish primary 2 percent risk-controlled trading results from "
      "non-executable full-period 0.1 percent shadow diagnostic evidence. "
      "The latter is for signal analysis only and never counts as validation. "
      "A source-verified completed generation-5 replay is supplied separately "
      "as long-term research memory, even when the latest rolling generations "
      "no longer contain those candidates. Its shadow results have negative "
      "mean R and PF<1 across both explored entry families. "
      "Generation-10 comparison memory, when present, contains all twelve original "
      "primary, full-period shadow, cost stress and annual training results. "
      "Do not select its nominal PF winner without checking sample size and shadow evidence. "
      "Use this comparison as a falsification benchmark, never as promotion evidence. "
      "Diagnose potential structural reasons for stop-heavy outcomes, "
      "but DO NOT declare a causal explanation from observational evidence. "
      "Prioritize a materially different entry/exit hypothesis or a "
      "predeclared training-only market-regime test. "
      "Do not optimize dozens of session filters on the same training sample "
      "and call the best performing slice an independently proven edge. "
      "A hypothesis must explain why a signal may improve net expectancy. "
      "All signals must rely on CLOSED candles; no lookahead or repaint. "
      "Immutable risk is 2 percent per trade, 5 percent daily DD and "
      "10 percent total DD. Never ask for untouched holdout data. "
      "Never call any public repository strategy 'proven profitable' "
      "without controlled independent evidence. "
      "If expression_v1 is not allowed choose one of the supplied legacy entries.")
    context=build_research_context(prior,allowed,replay_context,sources)
    if champion is not None:
        context["champion_for_diagnosis_only"]=champion
        context["champion_not_approved_or_eligible_for_promotion"]=True
    # Evidence budget is independent from model token capacity; no 8-run cutoff.
    # Large model capacity is useful for deep audits, but the first live
    # connection must not ship megabytes before an endpoint is healthy.
    # Preserve research memory while bounding request and transport latency.
    context["prior"]=prior[-12:]
    context["prior_count_total"]=len(prior)
    if isinstance(context.get("completed_replay_memory"),dict):
        mem=dict(context["completed_replay_memory"])
        mem.pop("per_candidate",None) # full 12 records remain available in GitHub
        context["completed_replay_memory"]=mem
    user_content=json.dumps(context,allow_nan=False)
    if len(user_content)>2500000:
        context["prior"]=prior[-120:]
        context["evidence_truncated"]=True
        user_content=json.dumps(context,allow_nan=False)
    payload={"model":model,"messages":[{"role":"system","content":system},
              {"role":"user","content":user_content}],
             "max_tokens":4096}
    req=urllib.request.Request(endpoint,data=json.dumps(payload).encode(),
        headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
    opener=urllib.request.build_opener(NoRedirect())
    for attempt in range(1,MAX_ATTEMPTS+1):
        category="other"; retry_after=None
        try:
            with opener.open(req,timeout=85) as response:
                body=response.read(65537)
            if len(body)>65536:raise ValueError("Oversized AI response")
            obj=parse_nvidia_choice(json.loads(body),key)
            # Keep a reviewable rejection category without logging any
            # model content, secrets, URLs or market data.
            try:
                c=validate(obj["candidate"])
            except (ValueError,TypeError,KeyError) as exc:
                print("NVIDIA_PROPOSAL_SCHEMA_REJECTED",type(exc).__name__,flush=True)
                raise
            if any(type(obj[x]) is not str or not 5<=len(obj[x])<=400
                   for x in ("hypothesis","reason")):raise ValueError("Invalid hypothesis")
            LAST_PROVIDER_CATEGORY="success"
            return c,obj["hypothesis"],"ai",obj["reason"]
        except urllib.error.HTTPError as exc:
            category=classify_http(exc.code)
            print("NVIDIA HTTP status:",exc.code,"class:",category,flush=True)
            retry_after=safe_retry_after(exc.headers.get("Retry-After") if exc.headers else None)
        except (urllib.error.URLError,TimeoutError,OSError) as exc:
            category="network"
            # Only exception type, never URL, token, body or headers.
            print("NVIDIA transport exception type:",type(exc).__name__,flush=True)
        except (ValueError,KeyError,TypeError,IndexError) as exc:
            category="invalid_response"
            print("NVIDIA_FINAL_RESPONSE_REJECTED",type(exc).__name__,flush=True)
        LAST_PROVIDER_CATEGORY=category
        # NVIDIA documents HTTP 429 as a daily budget limit. Avoid three
        # retries of the same exhausted allowance within every run.
        if category=="rate_limit":
            print("NVIDIA_RATE_LIMIT_COOLDOWN_UNTIL_NEXT_UTC_DAY",flush=True)
            return None
        wait=retry_wait(category,attempt,retry_after)
        if wait is None:
            print("AI hypothesis rejected; safe fallback category:",category)
            return None
        time.sleep(wait)
    return None

def main():
    Path("strategy-output").mkdir(exist_ok=True)
    from research_manager import permitted_entries
    archive={}
    generation,history,used,previous_audit=inventory(archive)
    # Read-only, source-backed long-term memory; it does not change decisions
    # by itself and can never bypass risk or training/validation gates.
    replay_context=load_memory(gh,used)
    if archive:
        replay_context["generation_10_comparison"]=archive
    current_count=len(history)-MAX_EXPERIMENTS
    if current_count>=MAX_EXPERIMENTS:
        raise ValueError("Campaign inventory unexpectedly full")
    key=os.environ.get("NVIDIA_API_KEY","")
    proposal=None
    provider_category="not_configured" if not key else "not_attempted"
    if key and provider_daily_cooldown(history):
        print("NVIDIA_DAILY_BUDGET_COOLDOWN_FROM_RESEARCH_HISTORY",flush=True)
        provider_category="rate_limit"
    elif key:
        # Provider-specific cooldown is already checked against published
        # NVIDIA outcomes above; old journal state belongs to Quotum.
        cooldown=None
        if cooldown is None:
            try:
                proposal=propose_with_ai(history,key,permitted_entries(generation),replay_context)
                provider_category=LAST_PROVIDER_CATEGORY or "unknown"
            except ValueError:
                provider_category="invalid_configuration"
                print("NVIDIA provider variables unavailable or invalid; deterministic research fallback")
        else:
            provider_category="existing_circuit_breaker"
    if proposal:
        candidate,hypothesis,origin,diagnostic_reason=proposal
        if candidate["entry"] not in permitted_entries(generation) or candidate_id(candidate) in used:
            print("NVIDIA_VALID_PROPOSAL_DUPLICATE_OR_UNAVAILABLE_ENTRY",flush=True)
            provider_category="duplicate_or_forbidden"
            proposal=None
    if proposal is None:
        candidate,hypothesis=select_research_fallback(history,permitted_entries(generation),used,replay_context)
        origin="bounded_fallback"
        diagnostic_reason="NVIDIA unavailable/rejected; reviewed structurally different expression candidate prioritized"
    plan={"schema_version":1,"provider_name":"nvidia",
          "provider_category":provider_category,
          "proposed_at_utc":datetime.now(timezone.utc).isoformat(),
          "replay_memory_source_run_id":replay_context["source_run_id"],
          "replay_memory_digest":replay_context["source_artifact_digest"],
          "research_references":find_references(),"candidate":candidate,"candidate_id":candidate_id(candidate),
          "hypothesis":hypothesis,"diagnostic_reason":diagnostic_reason,
          "origin":origin,"experiment_sequence":current_count+1,
          "generation":generation,"previous_generation_audit":previous_audit,
          "campaign_started_at_utc":(__import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat() if current_count==0 else None),
          "experiment_budget":MAX_EXPERIMENTS,"strategy_approved":False,
          "training_only":True}
    Path("strategy-output/plan.json").write_text(json.dumps(plan,indent=2,sort_keys=True)+"\n")
    print("STRATEGY_PLAN",plan["candidate_id"],origin,"generation",generation,plan["experiment_sequence"],"/",MAX_EXPERIMENTS)

if __name__=="__main__":
    main()
