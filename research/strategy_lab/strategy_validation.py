"""Strict training-gated chronological validation, never selection/optimization.

No MQL5 generation or real order execution; no holdout access in signals.
"""
import hashlib
import json
import math
from pathlib import Path

import pandas as pd
from strategy_lab import validate,candidate_id,strategy_signals
from backtest_v3 import simulate
from trade_diagnosis import analyze

VAL_START=pd.Timestamp("2025-05-01",tz="UTC")
VAL_END=pd.Timestamp("2026-02-01",tz="UTC")
WARMUP_START=pd.Timestamp("2025-01-01",tz="UTC")
RISK={"risk_per_trade_pct":2.0,"daily_dd_pct":5.0,"max_total_dd_pct":10.0}

def training_gate(result):
    if not isinstance(result,dict):return False
    metric_names=("profit_factor","max_equity_drawdown_estimate",
                  "net_closed_pnl_idr","trades")
    if any(type(result.get(x)) not in (float,int) or not math.isfinite(result[x])
           for x in metric_names):
        return False
    return (result["profit_factor"]>=1.5
            and result["max_equity_drawdown_estimate"]<=.10
            and result["net_closed_pnl_idr"]>0
            and result["trades"]>=300
            and result.get("halted_by_total_dd") is False)

def verify_frozen(source):
    c=validate(source.get("candidate"))
    if (source.get("candidate_id")!=candidate_id(c)
        or source.get("strategy_approved") is not False
        or source.get("training_only") is not True
        or source.get("risk_policy")!=RISK
        or source.get("training_start")!="2023-01-01"
        or source.get("training_end_exclusive")!="2025-05-01"
        or not training_gate(source.get("candidate_result"))):
        raise ValueError("Candidate did not pass frozen training selection gate")
    return c

def validate_period(frame,candidate,files):
    if len(files)!=2 or {p.stem for p in files}!={"2025","2026"}:
        raise ValueError("Validation needs 2025 and 2026 verified shards")
    if frame.empty or frame.index.tz is None or frame.index.has_duplicates:
        raise ValueError("Invalid time-series chronology")
    if (frame.index.min()>WARMUP_START+pd.Timedelta(days=10) or
        frame.index.max()<VAL_END-pd.Timedelta(days=10)) :
        raise ValueError("Missing validation coverage")
    # Signal preparation sees ONLY periods strictly before validation end.
    frame=frame.loc[(frame.index>=WARMUP_START)&(frame.index<VAL_END)]
    signals=strategy_signals(frame,candidate)
    exit_policy=candidate.get("exit") if candidate.get("entry")=="expression_v1" else None
    trade_bars=frame.loc[(frame.index>=VAL_START)&(frame.index<VAL_END)]
    decisions=signals.loc[(signals.index>=VAL_START)&(signals.index<VAL_END)]
    result=simulate(trade_bars,decisions,3.5,.05,include_trades=True,exit_policy=exit_policy)
    diagnosis=analyze(result)
    result.pop("trade_ledger",None)
    fields=("trades","profit_factor","net_closed_pnl_idr",
            "max_equity_drawdown_estimate","halted_by_total_dd",
            "eligible_signals","rejected")
    return {"validation_only":True,"strategy_approved":False,
            "holdout_evaluated":False,"used_for_parameter_selection":False,
            "risk_policy":RISK,"start":"2025-05-01","end_exclusive":"2026-02-01",
            "market_data":"Dukascopy bid/ask M1 OHLCV",
            "data_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
            "candidate_id":candidate_id(candidate),"candidate":validate(candidate),
            "diagnosis":diagnosis,
            "result":{k:result.get(k) for k in fields},
            "limitations":"Not MT5 tick parity. No historical USD news, swap/margin, BE/trailing, broker parity or live execution."}

def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--frozen-candidate",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("shards",nargs=2,type=Path)
    args=p.parse_args()
    source=json.loads(args.frozen_candidate.read_text())
    c=verify_frozen(source)
    files=sorted(args.shards)
    frame=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    # Truncate immediately after reading to eliminate future feature construction.
    frame=frame.loc[frame.index<VAL_END]
    out=validate_period(frame,c,files)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(out,sort_keys=True,allow_nan=False,indent=2)+"\n")
    print("VALIDATION_FINISHED",out["candidate_id"],out["result"]["trades"])

if __name__=="__main__":
    main()
