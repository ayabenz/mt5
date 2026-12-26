"""G11#6 structural follow-up: replace simultaneous EMA cross, one factor at a time.

These are prespecified research hypotheses. Neither the entry-funnel
counts nor training PF may be treated as independent validation.
"""
import copy
import hashlib
import json
from pathlib import Path

import pandas as pd

from backtest_v3 import simulate
from strategy_lab import START,END,validate,strategy_signals,candidate_id
from research.g11_6.ablation import SOURCE,BASE_ID,variants

def comparisons(base):
    a=variants(base)["A_buy_only"]
    gate=a["buy_rule"]["args"]
    assert len(gate)==3
    rows={"A_buy_only":a}
    def make(name,which,extra=None):
        c=copy.deepcopy(a)
        if which=="drop":
            c["buy_rule"]={"op":"and","args":[copy.deepcopy(gate[0]),copy.deepcopy(gate[1])]}
        elif which=="replace":
            c["buy_rule"]["args"][2]=extra
        elif which=="indicator":
            spec,rule=extra
            c["indicators"].append(spec)
            c["buy_rule"]["args"][2]=rule
        else:raise ValueError("Unknown change")
        rows[name]=validate(c)
    def cmp(left,op,right):
        return {"op":op,"left":{"ref":left},
                "right":{"ref":right} if isinstance(right,str) else {"value":right}}
    make("N_donchian_volume", "drop")
    make("O_price_above_ema20_M5","replace",cmp("close","gt","fast"))
    make("P_price_above_ema50_H1","replace",cmp("close","gt","slow"))
    make("Q_rsi_M15_52","indicator",(
        {"id":"rsi_confirm","kind":"rsi","frame":"M15","period":14,"source":"close"},
        cmp("rsi_confirm","gt",52)))
    make("R_rsi_H1_52","indicator",(
        {"id":"rsi_confirm","kind":"rsi","frame":"H1","period":14,"source":"close"},
        cmp("rsi_confirm","gt",52)))
    make("S_roc_H1_positive","indicator",(
        {"id":"roc_confirm","kind":"roc","frame":"H1","period":12,"source":"close"},
        cmp("roc_confirm","gt",0)))
    if len({candidate_id(c) for c in rows.values()})!=len(rows):
        raise ValueError("Duplicate structural hypothesis")
    return rows

def main():
    source=json.loads(SOURCE.read_text())
    if candidate_id(source["candidate"])!=BASE_ID:
        raise ValueError("Source baseline changed")
    files=[Path(f"input/{year}.parquet") for year in (2023,2024,2025)]
    digests={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    if digests!=source["data_sha256"]:raise ValueError("Training shard digest mismatch")
    frame=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    frame=frame.loc[(frame.index>=START)&(frame.index<END)]
    if len(frame)<500000 or frame.index.has_duplicates or frame.index.tz is None:
        raise ValueError("Invalid training data")
    target=Path("structural-output");target.mkdir(exist_ok=True)
    rows=[]
    markdown=["# G11#6 structural entry exploration","",
        "Training-only Python M1 OHLC proxy; synthetic shadow lots are not executable.",
        "No validation/holdout access, no strategy approval, no auto-selection.","",
        "| Variant | Signal candles | Normal trades | PF normal | DD normal | Halted | Shadow trades | PF shadow | Stress PF |",
        "|---|---:|---:|---:|---:|---|---:|---:|---:|"]
    def fmt(v):return "n/a" if v is None else str(round(v,4)) if type(v) is float else str(v)
    for name,c in comparisons(source["candidate"]).items():
        decision=strategy_signals(frame,c)
        n=int(decision["signal"].eq(1).sum())
        normal=simulate(frame,decision,3.5,.05,exit_policy=c["exit"])
        shadow=simulate(frame,decision,3.5,.05,
            risk=.001,diagnostic_only=True,exit_policy=c["exit"])
        stress=simulate(frame,decision,7,.10,exit_policy=c["exit"])
        row={"name":name,"candidate_id":candidate_id(c),
            "signal_candles":n,
            "normal":{k:normal[k] for k in ("trades","profit_factor","net_closed_pnl_idr","max_equity_drawdown_estimate","halted_by_total_dd")},
            "shadow":{k:shadow[k] for k in ("trades","profit_factor","net_closed_pnl_idr","max_equity_drawdown_estimate")},
            "stress":{k:stress[k] for k in ("trades","profit_factor","max_equity_drawdown_estimate","halted_by_total_dd")},
            "training_only":True,"strategy_approved":False,
            "sample_adequate":normal["trades"]>=300 and shadow["trades"]>=300,
            "promotion_allowed":False}
        if name=="A_buy_only":
            if abs(normal["profit_factor"]-1.4729301530252779)>1e-6 or abs(
                    shadow["profit_factor"]-1.0990240585590325)>1e-6:
                raise ValueError("G11#6 A baseline reproduction failed")
        rows.append(row)
        (target/(name+".json")).write_text(json.dumps(row,indent=2,allow_nan=False)+"\n")
        markdown.append("| "+" | ".join(map(fmt,(
            name,n,normal["trades"],normal["profit_factor"],
            normal["max_equity_drawdown_estimate"],normal["halted_by_total_dd"],
            shadow["trades"],shadow["profit_factor"],stress["profit_factor"])))+" |")
        (target/"README.md").write_text("\n".join(markdown)+"\n")
        print("STRUCTURAL",name,json.dumps(row,allow_nan=False),flush=True)
    (target/"summary.json").write_text(json.dumps({
        "data_sha256":digests,"source_candidate_id":BASE_ID,"variants":rows,
        "training_only":True,"validation_evaluated":False,"holdout_evaluated":False,
        "strategy_approved":False},indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main()
