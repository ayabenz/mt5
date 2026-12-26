"""Training-only, pre-registered expanding-window walk-forward for G11#6.

No validation/holdout data, no adaptive tuning on evaluation folds.
One strategy is selected from prior data before each following 4-month window.
When evidence is insufficient the system abstains rather than back-filling a winner.
"""
import hashlib
import json
from pathlib import Path

import pandas as pd

from backtest_v3 import simulate
from strategy_lab import START,END,strategy_signals,candidate_id
from research.g11_6.ablation import SOURCE,BASE_ID,phase2

# First 12 months are for discovery; subsequent tests are disjoint 4-month
# blocks strictly within original training (never independent validation).
FOLDS=(
    ("2023-01-01","2024-01-01","2024-05-01"),
    ("2023-01-01","2024-05-01","2024-09-01"),
    ("2023-01-01","2024-09-01","2025-01-01"),
    ("2023-01-01","2025-01-01","2025-05-01"),
)
MIN_TRAIN_TRADES=30

def select_candidate(training_results, min_trades=MIN_TRAIN_TRADES):
    """Never see test-period returns in the selector."""
    eligible=[]
    for name,result in training_results.items():
        pf=result.get("profit_factor")
        count=result.get("trades",0)
        if (isinstance(pf,(int,float)) and pf>1
            and count>=min_trades
            and result.get("halted_by_total_dd") is False
            and result.get("max_equity_drawdown_estimate",1)<.10):
            # Sort by risk-adjusted, sample-penalized return; deterministic ties.
            weight=(pf-1)*min(1.,count/300.)*(1-result["max_equity_drawdown_estimate"]/.10)
            eligible.append((weight,name))
    return sorted(eligible,key=lambda t:(-t[0],t[1]))[0][1] if eligible else None

def reject_reasons(result,min_trades=MIN_TRAIN_TRADES):
    """Auditable fail-closed classification; no relaxation of thresholds."""
    pf=result.get("profit_factor")
    count=result.get("trades")
    dd=result.get("max_equity_drawdown_estimate")
    reasons=[]
    if type(count) is not int or count<min_trades:
        reasons.append("insufficient_training_trades")
    if type(pf) not in (int,float) or not (pf>1):
        reasons.append("profit_factor_not_above_one")
    if result.get("halted_by_total_dd") is not False:
        reasons.append("drawdown_halt")
    if type(dd) not in (int,float) or not (dd<.10):
        reasons.append("drawdown_not_below_10pct")
    return reasons

def evaluate(frame,candidates):
    if frame.index.tz is None or frame.index.has_duplicates:
        raise ValueError("Invalid chronology")
    if frame.index.min()<START or frame.index.max()>=END:
        raise ValueError("Outside training window")
    signals={name:strategy_signals(frame,c) for name,c in candidates.items()}
    folds=[]
    for start,train_end,test_end in FOLDS:
        t0,t1,t2=[pd.Timestamp(x,tz="UTC") for x in (start,train_end,test_end)]
        assert START<=t0<t1<t2<=END
        training_frame=frame.loc[(frame.index>=t0)&(frame.index<t1)]
        training_results={}
        for name,c in candidates.items():
            training_signal=signals[name].loc[(signals[name].index>=t0)&(signals[name].index<t1)]
            # Shadow here is for deterministic training-only selection;
            # it cannot bypass independent EA promotion gates.
            result=simulate(training_frame,training_signal,3.5,.05,
                risk=.001,diagnostic_only=True,exit_policy=c["exit"])
            training_results[name]={k:result.get(k) for k in (
                "trades","profit_factor","net_closed_pnl_idr",
                "max_equity_drawdown_estimate","halted_by_total_dd")}
        rejection={name:reject_reasons(r) for name,r in training_results.items()}
        chosen=select_candidate(training_results)
        if chosen is not None and rejection[chosen]:
            raise ValueError("Selector admitted a rejected candidate")
        fold={"training_start":start,"training_end_exclusive":train_end,
            "test_start":train_end,"test_end_exclusive":test_end,
            "selected_prior_to_test":chosen,"selection_min_trades":MIN_TRAIN_TRADES,
            "training_results":training_results,"training_rejection_reasons":rejection,
            "test_result":None,
            "abstained":chosen is None}
        if chosen is not None:
            test_frame=frame.loc[(frame.index>=t1)&(frame.index<t2)]
            test_signal=signals[chosen].loc[
                (signals[chosen].index>=t1)&(signals[chosen].index<t2)]
            # Identical test execution policy; independent cash reset per fold.
            result=simulate(test_frame,test_signal,3.5,.05,
                exit_policy=candidates[chosen]["exit"])
            fold["test_result"]={k:result.get(k) for k in (
                "trades","profit_factor","net_closed_pnl_idr",
                "max_equity_drawdown_estimate","halted_by_total_dd")}
        folds.append(fold)
    return {"schema_version":1,"training_only":True,
        "validation_evaluated":False,"holdout_evaluated":False,
        "independent_oos_evaluated":False,"strategy_approved":False,
        "retrospective_walk_forward":True,"selection_locked_before_each_fold":True,
        "abstained_folds":sum(f["abstained"] for f in folds),
        "evaluated_folds":sum(not f["abstained"] for f in folds),
        "folds":folds,"no_ea_promotion":True}

def main():
    original=json.loads(SOURCE.read_text())
    if candidate_id(original["candidate"])!=BASE_ID:
        raise ValueError("Baseline id changed")
    files=[Path(f"input/{y}.parquet") for y in (2023,2024,2025)]
    digests={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    if digests!=original["data_sha256"]:
        raise ValueError("Market data does not match original G11#6")
    frame=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    frame=frame.loc[(frame.index>=START)&(frame.index<END)]
    if len(frame)<500000 or frame.index.has_duplicates:
        raise ValueError("Incomplete or duplicate training data")
    result=evaluate(frame,phase2(original["candidate"]))
    result["data_sha256"]=digests
    target=Path("walk-forward-output");target.mkdir(exist_ok=True)
    (target/"report.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    doc=["# G11#6 expanding-window walk-forward (training only)","",
         "These folds are retrospective training, NOT independent validation.",
         "An abstention means the preceding window could not support a candidate.",
         "","| Training ends | Test ends | Selected before test | Test PF | Test trades | Test DD |",
         "|---|---|---|---:|---:|---:|"]
    for fold in result["folds"]:
        t=fold["test_result"] or {}
        def fmt(x):return "n/a" if x is None else str(round(x,4)) if isinstance(x,float) else str(x)
        doc.append("| "+" | ".join([fold["training_end_exclusive"],fold["test_end_exclusive"],
            fold["selected_prior_to_test"] or "ABSTAIN",
            fmt(t.get("profit_factor")),fmt(t.get("trades")),
            fmt(t.get("max_equity_drawdown_estimate"))])+" |")
        print("WF_FOLD",fold["test_start"],fold["selected_prior_to_test"] or "ABSTAIN",
            json.dumps(fold["test_result"],allow_nan=False))
        if fold["abstained"]:
            counts={}
            for reason_list in fold["training_rejection_reasons"].values():
                for reason in reason_list:counts[reason]=counts.get(reason,0)+1
            print("WF_ABSTENTION_REASONS",fold["test_start"],json.dumps(counts,sort_keys=True))
    (target/"README.md").write_text("\n".join(doc)+"\n")
    print("WF_SUMMARY",result["evaluated_folds"],"evaluated",result["abstained_folds"],"abstained")

if __name__=="__main__":
    main()
