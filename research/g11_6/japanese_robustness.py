"""P4/P5: predeclared training-only parameter stability and walk-forward.
Gate abstains on inadequate trading samples. Validation and holdout are untouched.
"""
import hashlib
import json
from pathlib import Path
import pandas as pd
from backtest_v3 import simulate
from strategy_lab import START,END
from research.g11_6.ablation import SOURCE,BASE_ID,variants
from strategy_lab import candidate_id,strategy_signals
from research.g11_6.japanese_indicators import build,self_test

# Explicitly freeze the hypotheses prior to any evaluation.
NAMES=("tk_cross","tk_cross_mtf","renko_fixed_2_reversal_mtf","renko_atr_reversal_mtf")
FOLDS=(("2023-01-01","2024-01-01","2024-05-01"),
       ("2023-01-01","2024-05-01","2024-09-01"),
       ("2023-01-01","2024-09-01","2025-01-01"),
       ("2023-01-01","2025-01-01","2025-05-01"))
POLICIES=({"sl_atr":2.,"reward_risk":2.5},
          {"sl_atr":1.5,"reward_risk":1.5},
          {"sl_atr":1.5,"reward_risk":2.5})
MIN_TRADES=100

def select(results):
    eligible=[]
    for name,r in results.items():
        pf=r.get("profit_factor");dd=r.get("max_equity_drawdown_estimate")
        if (r["trades"]>=MIN_TRADES and isinstance(pf,(int,float)) and pf>=1.5
            and isinstance(dd,(int,float)) and dd<=.1
            and r.get("halted_by_total_dd") is False):
            eligible.append((pf,name))
    return sorted(eligible,key=lambda p:(-p[0],p[1]))[0][1] if eligible else None

def run(data):
    self_test()
    decisions=build(data)
    # freeze the four named hypotheses; every pair receives same policy and costs
    named={name:decisions[name] for name in NAMES}
    stability=[]
    for name in NAMES:
        for exit_policy in POLICIES:
            shadow=simulate(data,named[name],3.5,.05,risk=.001,diagnostic_only=True,exit_policy=exit_policy)
            primary=simulate(data,named[name],3.5,.05,risk=.01,exit_policy=exit_policy)
            stability.append({"name":name,"exit":exit_policy,
                "shadow":{k:shadow.get(k) for k in ("trades","profit_factor","max_equity_drawdown_estimate")},
                "primary":{k:primary.get(k) for k in ("trades","profit_factor","max_equity_drawdown_estimate","halted_by_total_dd")},
                "minimum_300_primary_trades_met":primary["trades"]>=300})
    folds=[]
    for start,train_end,test_end in FOLDS:
        start,train_end,test_end=[pd.Timestamp(s,tz="UTC") for s in (start,train_end,test_end)]
        assert START<=start<train_end<test_end<=END
        train=data.loc[(data.index>=start)&(data.index<train_end)]
        test=data.loc[(data.index>=train_end)&(data.index<test_end)]
        training_results={}
        # The selector sees NO test simulation or results.
        for name in NAMES:
            signal=named[name].loc[(named[name].index>=start)&(named[name].index<train_end)]
            training_results[name]=simulate(train,signal,3.5,.05,risk=.001,diagnostic_only=True,exit_policy=POLICIES[0])
        chosen=select(training_results)
        outcome=None
        if chosen:
            signal=named[chosen].loc[(named[chosen].index>=train_end)&(named[chosen].index<test_end)]
            outcome=simulate(test,signal,3.5,.05,risk=.01,exit_policy=POLICIES[0])
        folds.append({"train_start":str(start),"selection_cutoff":str(train_end),
            "test_end_exclusive":str(test_end),"selected_before_test":chosen,
            "abstained":chosen is None,
            "training":{n:{k:v.get(k) for k in ("trades","profit_factor","max_equity_drawdown_estimate")} for n,v in training_results.items()},
            "test":{k:outcome.get(k) for k in ("trades","profit_factor","max_equity_drawdown_estimate","halted_by_total_dd")} if outcome else None})
    return {"predeclared_candidates":NAMES,"policies":POLICIES,"training_only":True,
        "validation_evaluated":False,"holdout_evaluated":False,
        "independent_oos_evaluated":False,"approved":False,"no_ea_promotion":True,
        "minimum_training_shadow_trades":MIN_TRADES,"minimum_promotion_trades":300,
        "parameter_grid":stability,"walk_forward":folds,
        "abstained_folds":sum(f["abstained"] for f in folds)}

def main():
    original=json.loads(SOURCE.read_text())
    assert candidate_id(original["candidate"])==BASE_ID
    files=[Path(f"input/{y}.parquet") for y in (2023,2024,2025)]
    digests={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    assert digests==original["data_sha256"]
    data=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    data=data.loc[(data.index>=START)&(data.index<END)]
    assert len(data)>500000 and not data.index.has_duplicates and data.index.tz is not None
    report=run(data)
    report["data_sha256"]=digests
    out=Path("japanese-robustness-output");out.mkdir(exist_ok=True)
    (out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    for item in report["parameter_grid"]:
        print("STABILITY",item["name"],item["exit"],item["primary"],flush=True)
    for fold in report["walk_forward"]:
        print("WALK_FORWARD",fold["selection_cutoff"],fold["selected_before_test"] or "ABSTAIN",fold["test"],flush=True)
    print("ROBUSTNESS_SUMMARY",report["abstained_folds"],"abstained of",len(FOLDS))
if __name__=="__main__":main()
