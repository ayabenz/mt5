"""Focused training follow-up; no validation or holdout access.
Predeclared ablations of diagnostic winner and primary challengers.
"""
import hashlib
import json
from pathlib import Path
import pandas as pd
from research.g11_6.japanese_indicators import build,self_test
from research.g11_6.ablation import SOURCE,BASE_ID,variants
from strategy_lab import START,END,candidate_id,strategy_signals
from backtest_v3 import simulate

NAMES=("renko_fixed_2_reversal_mtf","tk_cross","tk_cross_mtf","renko_atr_reversal_mtf")
BASE_EXIT={"sl_atr":2.0,"reward_risk":2.5}

def cases(decisions):
    yield "g11_6_buy_baseline",decisions["g11_6_buy_baseline"],BASE_EXIT
    for name in NAMES:
        d=decisions[name]
        yield name+"_control",d,BASE_EXIT
        for side,label in [(1,"buy"),(-1,"sell")]:
            yield name+"_"+label,d.assign(signal=d.signal.where(d.signal==side,0)),BASE_EXIT
        for sl,rr in [(1.5,1.5),(1.5,2.5),(2.0,1.5)]:
            yield name+f"_sl{sl}_rr{rr}",d,{"sl_atr":sl,"reward_risk":rr}

def summarize(result):
    ledger=result.pop("trade_ledger")
    groups={}
    for t in ledger:
        key=t["entry"][:4]+("_buy" if t["direction"]==1 else "_sell")
        groups.setdefault(key,[]).append(t["pnl_idr"])
    breakdown={}
    for key,values in groups.items():
        gp=sum(x for x in values if x>0);gl=-sum(x for x in values if x<0)
        breakdown[key]={"trades":len(values),"pf":gp/gl if gl else None,"net_idr":sum(values)}
    result["year_direction_breakdown"]=breakdown
    result["average_r_multiple"]=sum(t["realized_r_multiple"] for t in ledger)/len(ledger) if ledger else None
    return result,ledger

def main():
    self_test()
    source=json.loads(SOURCE.read_text())
    assert candidate_id(source["candidate"])==BASE_ID
    files=[Path(f"input/{y}.parquet") for y in (2023,2024,2025)]
    digests={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    assert digests==source["data_sha256"]
    data=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    data=data.loc[(data.index>=START)&(data.index<END)]
    assert len(data)>500000 and not data.index.has_duplicates and data.index.tz is not None
    decisions=build(data)
    decisions["g11_6_buy_baseline"]=strategy_signals(data,variants(source["candidate"])["A_buy_only"])
    experiments=list(cases(decisions))
    assert len(experiments)==25 and len({x[0] for x in experiments})==25
    out=Path("japanese-focused-output");out.mkdir(exist_ok=True)
    rows=[]
    for name,d,exit_policy in experiments:
        row={"name":name,"exit":exit_policy,"signals":int(d.signal.ne(0).sum())}
        for mode,commission,slippage,risk,diag in [("primary",3.5,.05,.01,False),("shadow",3.5,.05,.001,True),("stress",7,.10,.01,False)]:
            result=simulate(data,d,commission,slippage,risk=risk,diagnostic_only=diag,exit_policy=exit_policy,include_trades=True)
            result,ledger=summarize(result)
            row[mode]=result
            pd.DataFrame(ledger).to_csv(out/(name+"_"+mode+"_trades.csv"),index=False)
        rows.append(row)
        (out/"summary.json").write_text(json.dumps({"training_only":True,"validation_evaluated":False,"holdout_evaluated":False,"approved":False,"multiple_testing_warning":True,"news_mode":"technical_only_no_news","data_sha256":digests,"results":rows},indent=2,allow_nan=False))
        pd.json_normalize(rows).drop(columns=[c for c in pd.json_normalize(rows).columns if c.endswith("risk_events")],errors="ignore").to_csv(out/"comparison.csv",index=False)
        print("FOCUSED",name,json.dumps({m:{k:row[m].get(k) for k in ("trades","profit_factor","max_equity_drawdown_estimate","halted_by_total_dd","rejected","year_direction_breakdown")} for m in ("primary","shadow","stress")},allow_nan=False),flush=True)
if __name__=="__main__":main()
