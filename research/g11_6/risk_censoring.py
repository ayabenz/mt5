"""Executable-lot research diagnosis of G11#6 risk censoring.

Runs the exact same M1 OHLC simulator at 0.5%, 1%, and frozen 2% risk,
WITHOUT synthetic fractional lot sizing or disabling drawdown stops.
Lower risk sizes are diagnostic counterfactuals, NOT a change to the EA.
"""
import hashlib
import json
from pathlib import Path
import pandas as pd
from backtest_v3 import simulate
from strategy_lab import START,END,strategy_signals,candidate_id
from research.g11_6.ablation import SOURCE,BASE_ID,variants
from research.g11_6.entry_funnel import only_buy
from research.g11_6.temporal_ema import delayed_cross_conjunction

RISKS=(.005,.01,.02)
SIGNALS=("A_buy_only","N_donchian_volume","T3_recent_cross")

def run_matrix(frame,source):
    base=variants(source)["A_buy_only"]
    original=strategy_signals(frame,base)
    dv=strategy_signals(frame,only_buy(base,("donchian_cross","volume_surge")))
    cross=strategy_signals(frame,only_buy(base,("ema_cross",)))
    decisions={"A_buy_only":original,"N_donchian_volume":dv,
               "T3_recent_cross":delayed_cross_conjunction(dv,cross,3)}
    if not (decisions["T3_recent_cross"].signal.eq(1).sum()>=
            decisions["A_buy_only"].signal.eq(1).sum()):
        raise ValueError("Temporal extension unexpectedly excludes original signals")
    rows=[]
    for name in SIGNALS:
        signal=decisions[name]
        for risk in RISKS:
            result=simulate(frame,signal,3.5,.05,risk=risk,
                diagnostic_only=False,exit_policy=base["exit"])
            record={"signal":name,"risk_pct":risk*100,
                "frozen_production_risk_pct":2.0,
                "counterfactual_nonproduction":risk!=.02,
                "executable_min_lot_enforced":True,"drawdown_limits_enforced":True,
                "synthetic_fractional_lots":False,"strategy_approved":False,
                "training_only":True,
                "result":{k:result.get(k) for k in (
                    "trades","eligible_signals","rejected","profit_factor",
                    "net_closed_pnl_idr","max_equity_drawdown_estimate",
                    "halted_by_total_dd","open_position_at_end")}}
            rows.append(record)
            print("RISK_CENSOR",name,risk,json.dumps(record["result"],allow_nan=False),flush=True)
    return rows

def main():
    source=json.loads(SOURCE.read_text())
    if candidate_id(source["candidate"])!=BASE_ID:
        raise ValueError("Frozen G11#6 original differs")
    files=[Path(f"input/{year}.parquet") for year in (2023,2024,2025)]
    digest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    if digest!=source["data_sha256"]:
        raise ValueError("Changed original market source")
    frame=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    frame=frame.loc[(frame.index>=START)&(frame.index<END)]
    if frame.index.has_duplicates or frame.index.tz is None or len(frame)<500000:
        raise ValueError("Malformed training sample")
    rows=run_matrix(frame,source["candidate"])
    baseline=next(r for r in rows if r["signal"]=="A_buy_only" and r["risk_pct"]==2.0)
    b=baseline["result"]
    if (abs(b["profit_factor"]-1.4729301530252779)>1e-6
        or b["trades"]!=14
        or abs(b["max_equity_drawdown_estimate"]-.10419620076079769)>1e-8):
        raise ValueError("2% production baseline reproduction mismatch")
    report={"rows":rows,"training_only":True,
        "validation_evaluated":False,"holdout_evaluated":False,
        "strategy_approved":False,"risk_policy_modified":False,
        "frozen_production_risk_pct":2.0,"data_sha256":digest,
        "no_mt5_tick_parity":True,
        "limitation":"Executable min 0.01 lots are modeled, but broker margin, news, and real tick execution are unverified."}
    out=Path("risk-censor-output");out.mkdir(exist_ok=True)
    (out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    markdown=["# G11#6 executable-lot risk sensitivity — training only","",
        "Counterfactual risk levels are research only. Production risk remains frozen at 2%.",
        "No synthetic fractional lots, no disabled DD limits, no validation/holdout.","",
        "| Signal | Risk % | Trades | PF | DD % | Halted | Minlot rejections | Eligible signals |",
        "|---|---:|---:|---:|---:|---|---:|---:|"]
    for row in rows:
        v=row["result"]
        fmt=lambda a:"n/a" if a is None else f"{a:.4f}" if isinstance(a,float) else str(a)
        markdown.append("| "+" | ".join([
            row["signal"],fmt(row["risk_pct"]),fmt(v["trades"]),
            fmt(v["profit_factor"]),fmt(100*v["max_equity_drawdown_estimate"]),
            fmt(v["halted_by_total_dd"]),fmt(v["rejected"]["minlot"]),
            fmt(v["eligible_signals"])])+" |")
    (out/"README.md").write_text("\n".join(markdown)+"\n")

if __name__=="__main__":
    main()
