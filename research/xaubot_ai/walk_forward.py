#!/usr/bin/env python3
"""Causal SMC-inspired structure features and expanding-window XGBoost ablation.

Research-only: no order, no OHLC forward fill, no holdout. All features use
current COMPLETED M5 candle and earlier candles. Does NOT use future pivots.
"""
import argparse
import importlib.util
import json
import math
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("xaubot_base_experiment",HERE/"experiment.py")
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
SMC=["bos_up_12","bos_down_12","range_position_12","candle_body_fraction"]
HORIZON=5
TRAIN_FRACTIONS=(0.40,0.60,0.80)
TEST_SPAN_FRACTION=0.20

def structure(df,window=12):
    """Break of PRIOR 12 highs/lows; cold starts remain NaN.

    Compute separately in each continuous segment. No repainting future pivots.
    Candle timestamp is its completed/close timestamp, available only afterwards.
    """
    # Structure features are defined on short prefixes too; the shared
    # classifier input contract (>=300 bars) is enforced in compare().
    # This independent causal transform never needs future sample counts.
    if df.height<window+1:raise ValueError("Insufficient prior candles for structure features")
    if not {"time","open","high","low","close"}.issubset(df.columns):
        raise ValueError("Missing OHLC structure columns")
    n=df.height
    high=np.asarray(df["high"].to_numpy(),dtype=float)
    low=np.asarray(df["low"].to_numpy(),dtype=float)
    op=np.asarray(df["open"].to_numpy(),dtype=float)
    close=np.asarray(df["close"].to_numpy(),dtype=float)
    seg=np.asarray(base.segments(df),dtype=int)
    out=np.full((n,len(SMC)),np.nan,dtype=float)
    for i in range(window,n):
        if seg[i]!=seg[i-window]:continue
        hi=float(np.max(high[i-window:i]))
        lo=float(np.min(low[i-window:i]))
        width=hi-lo
        if width<=0:continue
        out[i,:]=[float(close[i]>hi),float(close[i]<lo),
                  (close[i]-lo)/width,
                  (close[i]-op[i])/max(high[i]-low[i],1e-9)]
    return out

def compare(df,upstream):
    from xgboost import XGBClassifier
    features=base.causal_check(df,upstream)
    smc=structure(df)
    times=np.asarray(df["time"].to_list(),dtype=object)
    seg=np.asarray(base.segments(df),dtype=int)
    n=df.height
    Xbase=np.asarray(features.select(base.FEATURES).to_numpy(),dtype=float)
    Xaug=np.column_stack([Xbase,smc])
    close=np.asarray(df["close"].to_numpy(),dtype=float)
    y=np.full(n,-1,dtype=int)
    positions=np.arange(n-HORIZON)
    same_segment=seg[positions]==seg[positions+HORIZON]
    y[positions[same_segment]]=(close[positions[same_segment]+HORIZON]>
                                close[positions[same_segment]]).astype(int)
    # Require identical samples for both variants; SMC warmup filters both.
    valid=(y>=0)&np.isfinite(Xaug).all(axis=1)
    if int(valid.sum())<300:raise ValueError("Insufficient fully observed session-safe labels")
    folds=[]
    for fraction in TRAIN_FRACTIONS:
        boundary=int(n*fraction)
        end=min(n,int(n*(fraction+TEST_SPAN_FRACTION)))
        # Training labels at i may refer to i+HORIZON. Keep strict purge.
        train=np.where(valid&(positions_to_mask(n)<boundary-HORIZON))[0]
        test=np.where(valid&(positions_to_mask(n)>=boundary)&(positions_to_mask(n)<end))[0]
        if len(train)<120 or len(test)<40:raise ValueError("Insufficient train/test in chronological fold")
        if max(train)+HORIZON>=min(test):raise AssertionError("Purged label/test overlap")
        if min(test)<=max(train):raise AssertionError("Chronological split failure")
        if len(set(y[train]))<2 or len(set(y[test]))<2:raise ValueError("Single class fold")
        majority=int(np.mean(y[train])>=0.5)
        fold={"train_start":str(times[train[0]]),
              "train_end":str(times[train[-1]]),
              "test_start":str(times[test[0]]),
              "test_end":str(times[test[-1]]),
              "train_samples":len(train),"test_samples":len(test),
              "purge_bars":HORIZON,
              "majority_baseline_accuracy":round(float(np.mean(y[test]==majority)),6)}
        for name,X in (("base",Xbase),("smc",Xaug)):
            model=XGBClassifier(n_estimators=35,max_depth=2,learning_rate=0.05,
                random_state=41,objective="binary:logistic",eval_metric="logloss",
                n_jobs=2,tree_method="hist")
            model.fit(X[train],y[train])
            prob=model.predict_proba(X[test])[:,1]
            fold[name+"_accuracy"]=round(float(np.mean((prob>=0.5)==y[test])),6)
            fold[name+"_brier"]=round(float(np.mean((prob-y[test])**2)),6)
        fold["smc_accuracy_minus_base"]=round(fold["smc_accuracy"]-fold["base_accuracy"],6)
        folds.append(fold)
    return {"source_type":"REAL_HISTDATA_CLASSIFICATION_ONLY",
            "source":"XAUBot pinned upstream FeatureEngineer plus causal BOS/no-future-pivot",
            "upstream_sha":base.SHA,"bars":n,
            "gaps_observed":int(seg[-1]),"labels_crossing_gaps":0,
            "horizon_bars":HORIZON,"structure_lookback_bars":12,
            "folds":folds,
            "tested_variants":["base","smc"],"trades_executed":0,
            "net_profit_idr":None,"profit_factor":None,
            "historical_news_tested":False,"real_tick_execution_tested":False,
            "selection_approved":False}

def positions_to_mask(n):
    return np.arange(n)

def main():
    import polars as pl
    p=argparse.ArgumentParser()
    p.add_argument("--upstream",type=Path,required=True)
    p.add_argument("--csv",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    df=pl.read_csv(args.csv,try_parse_dates=True)
    result=compare(df,args.upstream)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print("XAUBOT_SMC_WALK_FORWARD",json.dumps(result,separators=(",",":")))
if __name__=="__main__":main()
