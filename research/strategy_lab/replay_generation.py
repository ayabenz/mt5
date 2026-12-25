#!/usr/bin/env python3
"""Replay an immutable generation and compare 2% controlled / 0.1% shadow.

Training only. Never overwrites original experiments or changes strategy/risk.
Source records are read at a pinned research commit via the GitHub API.
"""
import argparse
import base64
import hashlib
import json
import math
import os
import re
import subprocess
from pathlib import Path

import pandas as pd
from backtest_v3 import simulate
from strategy_lab import START,END,candidate_id,strategy_signals,validate
from trade_diagnosis import analyze

REPO="repos/ayabenz/mt5"
RISK={"risk_per_trade_pct":2.0,"daily_dd_pct":5.0,"max_total_dd_pct":10.0}
COST={"commission_usd_per_lot_side":3.5,"slippage_usd_per_oz":0.05}
COLUMNS=("trades","eligible_signals","profit_factor","win_rate",
         "net_closed_pnl_idr","max_equity_drawdown_estimate",
         "halted_by_total_dd","open_position_at_end","rejected","risk_events",
         "diagnostic_only","shadow_fractional_lots","risk_per_trade_pct",
         "drawdown_limits_enforced","valid_for_ea_promotion","evaluated_to_end_of_input")

def api(path):
    return json.loads(subprocess.check_output(["gh","api",path],timeout=45))

def records(generation,ref):
    prefix=f"research/strategy_campaigns/generation_{generation:03d}/"
    listing=api(f"{REPO}/contents/{prefix[:-1]}?ref={ref}")
    if not isinstance(listing,list):raise ValueError("No experiment directory")
    paths=sorted(x["path"] for x in listing if x.get("type")=="file"
                 and re.fullmatch(r"experiment_[0-9a-f]{20}\.json",x.get("name","")))
    if len(paths)!=12:raise ValueError("Replay requires 12 immutable completed experiments")
    result=[]
    for path in paths:
        blob=api(f"{REPO}/contents/{path}?ref={ref}")
        if blob.get("encoding")!="base64":raise ValueError("Unknown source encoding")
        r=json.loads(base64.b64decode(blob["content"]))
        c=validate(r["candidate"])
        if (r.get("candidate_id")!=candidate_id(c)
            or r.get("experiment_sequence") not in range(1,13)
            or r.get("generation")!=generation
            or r.get("risk_policy")!=RISK
            or r.get("training_only") is not True
            or r.get("strategy_approved") is not False
            or r.get("training_start")!="2023-01-01"
            or r.get("training_end_exclusive")!="2025-05-01"
            or not isinstance(r.get("candidate_result"),dict)):
            raise ValueError("Historical experiment provenance invalid")
        result.append(r)
    result.sort(key=lambda x:x["experiment_sequence"])
    if [x["experiment_sequence"] for x in result]!=list(range(1,13)):
        raise ValueError("Duplicate or missing experiment sequence")
    return result

def load_training(files,expected):
    if {f.stem for f in files}!={"2023","2024","2025"}:
        raise ValueError("Wrong training shards")
    hashes={}
    for p in files:
        hashes[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
    if any(r.get("data_sha256")!=hashes for r in expected):
        raise ValueError("Historical training dataset differs; comparison invalid")
    frame=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    frame=frame.loc[(frame.index>=START)&(frame.index<END)]
    if (frame.index.tz is None or frame.index.has_duplicates or
        frame.empty or len(frame)<500000 or frame.index.max()>=END):
        raise ValueError("Missing or invalid training chronology")
    return frame,hashes

def measures(result):
    return {k:result.get(k) for k in COLUMNS}

def evaluate_one(frame,source):
    candidate=validate(source["candidate"])
    decision=strategy_signals(frame,candidate)
    ex=candidate.get("exit") if candidate["entry"]=="expression_v1" else None
    standard=simulate(frame,decision,3.5,.05,include_trades=True,exit_policy=ex)
    standard_diag=analyze(standard)
    standard.pop("trade_ledger",None)
    shadow=simulate(frame,decision,3.5,.05,risk=.001,include_trades=True,
                    exit_policy=ex,diagnostic_only=True)
    shadow_diag=analyze(shadow)
    shadow.pop("trade_ledger",None)
    if (standard.get("risk_per_trade_pct")!=2 or
        standard.get("drawdown_limits_enforced") is not True or
        shadow.get("risk_per_trade_pct")!=.1 or
        shadow.get("drawdown_limits_enforced") is not False or
        shadow.get("valid_for_ea_promotion") is not False or
        shadow.get("halted_by_total_dd") is not False):
        raise ValueError("Risk isolation not proven")
    prior=source["candidate_result"]
    diffs={k:{"historical":prior.get(k),"replayed":standard.get(k)}
           for k in ("trades","profit_factor","net_closed_pnl_idr",
                     "max_equity_drawdown_estimate","halted_by_total_dd")
           if not equivalent(prior.get(k),standard.get(k))}
    return {"experiment_sequence":source["experiment_sequence"],
            "candidate_id":source["candidate_id"],
            "candidate":candidate,
            "original_2pct":{k:prior.get(k) for k in
                ("trades","profit_factor","net_closed_pnl_idr",
                 "max_equity_drawdown_estimate","halted_by_total_dd")},
            "replay_2pct":measures(standard),
            "replay_2pct_diagnosis":standard_diag,
            "shadow_0_1pct":measures(shadow),
            "shadow_0_1pct_diagnosis":shadow_diag,
            "risk_replay_matches_historical":not bool(diffs),
            "differences_vs_original":diffs,
            "shadow_is_not_eligible_for_promotion":True,
            "training_only":True,"holdout_evaluated":False,
            "same_frozen_signals_and_execution_costs":True}

def equivalent(a,b):
    if a is None or b is None:return a is b
    if type(a) is bool or type(b) is bool:return a is b
    if type(a) in (int,float) and type(b) in (int,float):
        return math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-4)
    return a==b

def render_summary(results,gen,ref,hashes):
    rows=[]
    for r in results:
        base=r["replay_2pct"];shadow=r["shadow_0_1pct"]
        d=r["shadow_0_1pct_diagnosis"]
        rows.append({"experiment":r["experiment_sequence"],
                     "candidate_id":r["candidate_id"],
                     "primary_trades":base["trades"],
                     "primary_pf":base["profit_factor"],
                     "primary_dd":base["max_equity_drawdown_estimate"],
                     "shadow_trades":shadow["trades"],
                     "shadow_pf":shadow["profit_factor"],
                     "shadow_average_r":d["realized_r"]["mean"],
                     "shadow_dd":shadow["max_equity_drawdown_estimate"],
                     "matches_historical":r["risk_replay_matches_historical"]})
    comparison={"schema_version":1,"generation":gen,"pinned_evidence_ref":ref,
       "training_start":"2023-01-01","training_end_exclusive":"2025-05-01",
       "data_sha256":hashes,"risk_policy":RISK,"shadow_risk_pct":.1,
       "shadow_execution_is_synthetic":True,"training_only":True,
       "holdout_evaluated":False,"strategy_approved":False,
       "replay_complete":len(results)==12,
       "historical_replay_mismatch_count":sum(not x["risk_replay_matches_historical"] for x in results),
       "comparisons":rows}
    lines=[f"# Generation {gen} — 2% vs 0.1% diagnostic replay","",
       "**Training research only.** No real MT5 parity, historical news, or holdout.",
       "0.1% shadow uses fractional synthetic lots and observes drawdown without enforcing it; it is NOT an EA approval result.",
       "",
       "| # | 2% Trades | 2% PF | 2% Max DD | 0.1% Trades | 0.1% PF | Shadow mean R | Historical match |",
       "|---:|---:|---:|---:|---:|---:|---:|---|"]
    def num(v,p=False):
        if v is None:return "n/a"
        return f"{v*100:.2f}%" if p else f"{v:.3f}"
    for x in rows:
        lines.append("| "+" | ".join([str(x["experiment"]),str(x["primary_trades"]),
          num(x["primary_pf"]),num(x["primary_dd"],True),
          str(x["shadow_trades"]),num(x["shadow_pf"]),
          num(x["shadow_average_r"]),"yes" if x["matches_historical"] else "**no**"])+" |")
    lines+=["",f"Historical mismatch candidates: **{comparison['historical_replay_mismatch_count']}**.",
       "Do not compare nominal PnL at two different risk levels as a performance improvement.",
       "Original experiments remain immutable. This replay cannot promote or alter a candidate.",
       ""]
    return comparison,"\n".join(lines)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--generation",type=int,required=True)
    parser.add_argument("--evidence-ref",required=True)
    parser.add_argument("--output-dir",type=Path,default=Path("replay-output"))
    parser.add_argument("shards",nargs=3,type=Path)
    args=parser.parse_args()
    if args.generation<2 or not re.fullmatch(r"[0-9a-f]{64}",args.evidence_ref):
        raise ValueError("Pinned SHA-256 research evidence required")
    records_in=records(args.generation,args.evidence_ref)
    frame,hashes=load_training(args.shards,records_in)
    out=args.output_dir;out.mkdir(parents=True,exist_ok=True)
    results=[]
    for r in records_in:
        current=evaluate_one(frame,r)
        results.append(current)
        print("REPLAY",args.generation,r["experiment_sequence"],
              current["replay_2pct"]["trades"],current["shadow_0_1pct"]["trades"],
              "historical_match",current["risk_replay_matches_historical"],flush=True)
        (out/f"experiment_{r['experiment_sequence']:02d}.json").write_text(
            json.dumps(current,sort_keys=True,allow_nan=False,indent=2)+"\n")
    comparison,markdown=render_summary(results,args.generation,args.evidence_ref,hashes)
    (out/"summary.json").write_text(json.dumps(comparison,sort_keys=True,allow_nan=False,indent=2)+"\n")
    (out/"README.md").write_text(markdown)
    print("GENERATION_REPLAY_FINISHED",args.generation,len(results),
          "historical_mismatches",comparison["historical_replay_mismatch_count"])

if __name__=="__main__":
    main()
