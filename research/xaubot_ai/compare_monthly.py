#!/usr/bin/env python3
"""Audit monthly XAUBot feature-ablation artifacts.

This aggregates independent, reset-each-month research folds only.
NOT continuous walk-forward, not statistically independent P/L observations.
"""
import argparse,json
from pathlib import Path

MONTHS=("feb2025","mar2025","apr2025")
UPSTREAM="10301c8665443d2b83569840df65de49b6890cbe"

def audit_month(month,base,smc,hmm):
    if any(x.get("upstream_sha")!=UPSTREAM for x in (base,smc,hmm)):
        raise ValueError("Upstream version mismatch")
    if base.get("trades_executed")!=0 or smc.get("trades_executed")!=0 or hmm.get("orders_sent")!=0:
        raise ValueError("Trade execution found in research artifacts")
    if any(x.get("net_profit_idr") is not None or x.get("profit_factor") is not None
           for x in (base,smc,hmm)):
        raise ValueError("Trading profitability must not be claimed")
    if smc.get("labels_crossing_gaps")!=0 or hmm.get("labels_crossing_gaps")!=0:
        raise ValueError("Lookahead or cross-market-gap labels")
    if base.get("rows")!=smc.get("bars") or smc.get("bars")!=hmm.get("bars"):
        raise ValueError("Inconsistent candle counts")
    if len(smc.get("folds",[]))!=3 or len(hmm.get("folds",[]))!=3:
        raise ValueError("Require three predeclared chronological folds")
    rows=[]
    for k,(a,b) in enumerate(zip(smc["folds"],hmm["folds"]),start=1):
        for key in ("train_start","train_end","test_start","test_end","train_samples","test_samples","purge_bars","base_accuracy"):
            if a[key]!=b[key]:
                raise ValueError(f"Fold mismatch {month} {k} {key}")
        if a["purge_bars"]!=5 or not a["train_end"]<a["test_start"]:
            raise ValueError("Invalid chronological split")
        # Project training ends April 30, 2025 in UTC. The April provider
        # archive uses EST source timestamps and otherwise spills into
        # May 1 UTC (validation period). Fail closed on such artifacts.
        if a["test_end"] >= "2025-05-01 00:00:00" or a["train_end"] >= "2025-05-01 00:00:00":
            raise ValueError("Validation period May 2025 leaked into training evaluation")
        count=int(a["test_samples"])
        if count<40:raise ValueError("Insufficient test rows")
        naive=float(a["majority_baseline_accuracy"])
        if abs(naive-float(b["majority_accuracy"]))>1e-6:
            raise ValueError("Majority baseline mismatch")
        methods={"majority":naive,"xgboost":float(a["base_accuracy"]),
                 "smc":float(a["smc_accuracy"]),"hmm":float(b["hmm_accuracy"])}
        if any(not 0<=v<=1 for v in methods.values()):
            raise ValueError("Invalid accuracy")
        rows.append({"month":month,"fold":k,"test_samples":count,
                     "test_start":a["test_start"],"test_end":a["test_end"],**methods})
    return rows

def summarize(rows):
    total=sum(r["test_samples"] for r in rows)
    weighted={name:round(sum(x[name]*x["test_samples"] for x in rows)/total,6)
              for name in ("majority","xgboost","smc","hmm")}
    results={
        "research_only":True,"contiguous_multi_month_walkforward":False,
        "trades_executed":0,"real_tick_execution_tested":False,"net_profit_idr":None,
        "profit_factor":None,"historical_news_tested":False,
        "upstream_sha":UPSTREAM,"months":list(MONTHS),"folds":len(rows),
        "total_test_labels_overlapping_horizon":total,
        "weighted_classification_accuracy":weighted,
        "smc_better_than_majority_folds":sum(x["smc"]>x["majority"] for x in rows),
        "hmm_better_than_majority_folds":sum(x["hmm"]>x["majority"] for x in rows),
        "fold_results":rows,
        "interpretation":"Independent month-reset folds with overlapping five-bar labels; not continuous OOS, net P/L or statistically independent evidence."
    }
    return results

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    rows=[]
    for month in MONTHS:
        folder=args.root/month
        def read(name):
            return json.loads((folder/name).read_text("utf-8-sig"))
        rows.extend(audit_month(month,
             read(f"xaubot-histdata-{month}.json"),
             read(f"xaubot-{month}-smc-walkforward.json"),
             read(f"xaubot-{month}-hmm-walkforward.json")))
    result=summarize(rows)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf8")
    print("XAUBOT_THREE_MONTH_INDEPENDENT_AUDIT",json.dumps(
        {k:v for k,v in result.items() if k!="fold_results"},sort_keys=True))
if __name__=="__main__":main()
