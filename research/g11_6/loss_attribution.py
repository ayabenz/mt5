"""Training-only loss attribution across predeclared entry families.

This is an audit of CLOSED trades and simulator mechanics, not strategy
selection. No OOS access and no automated filtering of future trades.
"""
import hashlib
import json
from pathlib import Path

import pandas as pd

from backtest_v3 import simulate
from strategy_lab import START,END,strategy_signals,candidate_id
from research.g11_6.ablation import SOURCE,BASE_ID
from research.g11_6.successor_price_action import successors

def group_summary(ledger,key):
    groups={}
    for trade in ledger:
        value=key(trade)
        groups.setdefault(str(value),[]).append(trade)
    out={}
    for name,trades in sorted(groups.items()):
        pnl=[float(t["pnl_idr"]) for t in trades]
        wins=sum(x for x in pnl if x>0)
        losses=-sum(x for x in pnl if x<0)
        out[name]={
            "trades":len(trades),
            "net_pnl_idr":round(sum(pnl),2),
            "mean_realized_r":round(sum(t["realized_r_multiple"] for t in trades)/len(trades),6),
            "win_rate":sum(x>0 for x in pnl)/len(pnl),
            "profit_factor":wins/losses if losses>0 else None,
            "stop_exits":sum(t["reason"]=="stop" for t in trades),
            "take_exits":sum(t["reason"]=="take" for t in trades),
            "entry_bar_exits":sum(t["exit_on_entry_bar"] for t in trades)}
    return out

def diagnosis(trades):
    return {
        "by_utc_hour":group_summary(trades,lambda t:t["entry_hour_utc"]),
        "by_entry_year":group_summary(trades,lambda t:t["entry"][:4]),
        "by_direction":group_summary(trades,lambda t:"BUY" if t["direction"]==1 else "SELL"),
        "by_exit_reason":group_summary(trades,lambda t:t["reason"]),
        "all":group_summary(trades,lambda t:"all").get("all",{"trades":0}),
        "causal_only_for_explanation":True,
        "posthoc_filtering_prohibited":True}

def main():
    original=json.loads(SOURCE.read_text())
    if candidate_id(original["candidate"])!=BASE_ID:raise ValueError("G11#6 baseline changed")
    files=[Path(f"input/{year}.parquet") for year in (2023,2024,2025)]
    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    if hashes!=original["data_sha256"]:raise ValueError("Training data mismatch")
    frame=pd.concat([pd.read_parquet(f) for f in files]).sort_index()
    frame=frame.loc[(frame.index>=START)&(frame.index<END)]
    if len(frame)<500000 or frame.index.has_duplicates or frame.index.tz is None:
        raise ValueError("Invalid training source")
    target=Path("attribution-output");target.mkdir(exist_ok=True)
    summary={}
    lines=["# G11#6 trade-loss attribution — TRAINING ONLY","",
        "All results are descriptive. Do not cherry-pick profitable hours or years as an entry filter.",
        "The 0.1% synthetic diagnostic disables risk halts and uses fractional lots; it is not executable.",
        "No validation or untouched holdout was accessed.","",
        "| Candidate | Shadow trades | Shadow PF | Avg R | Stop exits | Entry-candle exits |",
        "|---|---:|---:|---:|---:|---:|"]
    for name,candidate in successors(original["candidate"]).items():
        decisions=strategy_signals(frame,candidate)
        result=simulate(frame,decisions,3.5,.05,risk=.001,diagnostic_only=True,
            include_trades=True,exit_policy=candidate["exit"])
        ledger=result.pop("trade_ledger")
        attr=diagnosis(ledger)
        assert attr["all"]["trades"]==result["trades"]
        row={"name":name,"candidate_id":candidate_id(candidate),
             "shadow_result":{k:result.get(k) for k in (
                "trades","profit_factor","net_closed_pnl_idr","max_equity_drawdown_estimate",
                "entry_bar_stops","entry_bar_takes","gap_stops","rejected")},
             "attribution":attr,
             "training_only":True,"validation_evaluated":False,
             "holdout_evaluated":False,"eligible_for_promotion":False,
             "do_not_optimize_from_this_report":True}
        summary[name]=row
        (target/f"{name}.json").write_text(json.dumps(row,indent=2,allow_nan=False)+"\n")
        overall=attr["all"]
        lines.append("| "+" | ".join(map(str,[
            name,result["trades"],round(result["profit_factor"] or 0,4),
            overall.get("mean_realized_r"),
            overall.get("stop_exits"),overall.get("entry_bar_exits")]))+" |")
        (target/"README.md").write_text("\n".join(lines)+"\n")
        print("ATTRIBUTION",name,json.dumps({
            "overall":overall,"years":attr["by_entry_year"],"directions":attr["by_direction"],
            "entry_exits":overall.get("entry_bar_exits"),
            "shadow_pf":result["profit_factor"]},allow_nan=False),flush=True)
    (target/"summary.json").write_text(json.dumps({
        "training_only":True,"validation_evaluated":False,
        "holdout_evaluated":False,"strategy_approved":False,
        "data_sha256":hashes,"results":summary},indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main()
