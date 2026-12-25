#!/usr/bin/env python3
"""Research-only 2-state Gaussian HMM: past-only forward FILTER, never smoothing.

Model fitted separately on each expanding TRAIN window. Fitted params stay
frozen across the test window. Closed M5 bars; no orders; no trading P/L.
"""
import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np
from scipy.special import logsumexp

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("xaubot_research_base",HERE/"experiment.py")
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
HORIZON=5
TRAIN_FRACTIONS=(0.40,0.60,0.80)
SPAN=0.20

def observations(df):
    """Causal emissions: completed M5 log return and relative candle range.

    Segment start has no prior close => NaN and a new independent forward chain.
    """
    base.verify(df)
    close=np.asarray(df["close"].to_numpy(),dtype=float)
    high=np.asarray(df["high"].to_numpy(),dtype=float)
    low=np.asarray(df["low"].to_numpy(),dtype=float)
    seg=np.asarray(base.segments(df),dtype=int)
    z=np.full((df.height,2),np.nan,dtype=float)
    for i in range(1,df.height):
        if seg[i]!=seg[i-1]:continue
        z[i,0]=1000.0*np.log(close[i]/close[i-1])
        z[i,1]=1000.0*(high[i]-low[i])/close[i]
    return z,seg

def grouped_sequences(indices,seg):
    """Respect market closures and any dropped emissions."""
    if len(indices)==0:return []
    lengths=[];start=0
    for k in range(1,len(indices)):
        if indices[k]!=indices[k-1]+1 or seg[indices[k]]!=seg[indices[k-1]]:
            lengths.append(k-start);start=k
    lengths.append(len(indices)-start)
    return lengths

def fit_train_only(emissions,segments,train_limit):
    from hmmlearn.hmm import GaussianHMM
    from sklearn.preprocessing import StandardScaler
    eligible=np.where((np.arange(len(emissions))<train_limit)&
                      np.isfinite(emissions).all(axis=1))[0]
    if len(eligible)<150:raise ValueError("Not enough completed training HMM observations")
    scaler=StandardScaler().fit(emissions[eligible])
    scaled=scaler.transform(emissions[eligible])
    lengths=grouped_sequences(eligible,segments)
    assert sum(lengths)==len(eligible)
    model=GaussianHMM(n_components=2,covariance_type="diag",
        n_iter=50,tol=1e-3,min_covar=1e-2,random_state=41)
    model.fit(scaled,lengths=lengths)
    if (not np.isfinite(model.means_).all() or
        not np.isfinite(model.covars_).all() or
        not np.isfinite(model.transmat_).all() or
        np.any(model.transmat_<0) or
        not np.allclose(model.transmat_.sum(axis=1),1.0)):
        raise ValueError("Degenerate HMM estimate")
    return model,scaler,len(eligible),len(lengths)

def _gaussian_logpdf_diag(z,means,covars):
    d=z[None,:]-means
    if np.any(covars<=0):raise ValueError("Invalid HMM state covariance")
    return -0.5*np.sum(np.log(2*np.pi*covars)+d*d/covars,axis=1)

def forward_filter(emissions,segments,model,scaler):
    """P(state_t | observed emissions <= t; frozen HMM params).

    Unlike hmmlearn.predict_proba this never calls forward-backward smoothing.
    """
    result=np.full((len(emissions),2),np.nan,dtype=float)
    logstart=np.log(np.clip(model.startprob_,1e-12,None))
    logtransition=np.log(np.clip(model.transmat_,1e-12,None))
    previous=None;prev_segment=None
    for i in range(len(emissions)):
        if not np.isfinite(emissions[i]).all():
            previous=None;prev_segment=None;continue
        state=segments[i]
        if prev_segment!=state:previous=None
        x=scaler.transform(emissions[i:i+1])[0]
        # hmmlearn's covars_ accessor expands diag covariances into full matrices.
        diag_cov=np.diagonal(model.covars_,axis1=-2,axis2=-1) if model.covars_.ndim==3 else model.covars_
        likelihood=_gaussian_logpdf_diag(x,model.means_,diag_cov)
        prediction=logstart if previous is None else logsumexp(previous[:,None]+logtransition,axis=0)
        posterior=prediction+likelihood
        posterior-=logsumexp(posterior)
        result[i]=np.exp(posterior)
        previous=posterior;prev_segment=state
    return result

def compare(df,upstream):
    from xgboost import XGBClassifier
    features=base.causal_check(df,upstream)
    emissions,segments=observations(df)
    n=df.height
    X=np.asarray(features.select(base.FEATURES).to_numpy(),dtype=float)
    close=np.asarray(df["close"].to_numpy(),dtype=float)
    y=np.full(n,-1,dtype=int)
    indices=np.arange(n-HORIZON)
    ok=segments[indices]==segments[indices+HORIZON]
    y[indices[ok]]=(close[indices[ok]+HORIZON]>close[indices[ok]]).astype(int)
    valid=(y>=0)&np.isfinite(X).all(axis=1)&np.isfinite(emissions).all(axis=1)
    time=df["time"].to_list()
    folds=[]
    for fraction in TRAIN_FRACTIONS:
        boundary=int(n*fraction);test_end=min(n,int(n*(fraction+SPAN)))
        train=np.where(valid&(np.arange(n)<boundary-HORIZON))[0]
        test=np.where(valid&(np.arange(n)>=boundary)&(np.arange(n)<test_end))[0]
        if len(train)<120 or len(test)<40:raise ValueError("No complete market-session test fold")
        if max(train)+HORIZON>=min(test):raise AssertionError("Label/prediction overlap")
        if len(np.unique(y[train]))<2 or len(np.unique(y[test]))<2:raise ValueError("Single-class fold")
        # Train HMM and preprocessing on strict training-only prefix.
        model,scaler,used,chains=fit_train_only(emissions,segments,boundary-HORIZON)
        # Filtering may traverse test sequences but is strictly forward-only.
        proba=forward_filter(emissions,segments,model,scaler)
        if not np.isfinite(proba[np.r_[train,test]]).all():raise ValueError("Missing HMM posterior")
        if not np.allclose(proba[test].sum(axis=1),1.0):raise AssertionError("Invalid probabilities")
        majority=int(np.mean(y[train])>=0.5)
        fold={"train_start":str(time[train[0]]),"train_end":str(time[train[-1]]),
            "test_start":str(time[test[0]]),"test_end":str(time[test[-1]]),
            "train_samples":int(len(train)),"test_samples":int(len(test)),
            "purge_bars":HORIZON,"hmm_training_emissions":used,
            "hmm_training_chains":chains,"hmm_states":2,
            "majority_accuracy":round(float(np.mean(y[test]==majority)),6)}
        for name,columns in (("base",X),("hmm",np.column_stack([X,proba]))):
            m=XGBClassifier(n_estimators=35,max_depth=2,learning_rate=0.05,
                random_state=41,objective="binary:logistic",eval_metric="logloss",
                n_jobs=2,tree_method="hist")
            m.fit(columns[train],y[train])
            prediction=m.predict_proba(columns[test])[:,1]
            fold[name+"_accuracy"]=round(float(np.mean((prediction>=0.5)==y[test])),6)
            fold[name+"_brier"]=round(float(np.mean((prediction-y[test])**2)),6)
        fold["hmm_minus_base_accuracy"]=round(fold["hmm_accuracy"]-fold["base_accuracy"],6)
        folds.append(fold)
    return {"source":"REAL_HISTDATA_CLASSIFICATION_ONLY",
        "upstream_sha":base.SHA,"bars":n,"market_segments":int(segments[-1]+1),
        "labels_crossing_gaps":0,"horizon_bars":HORIZON,"folds":folds,
        "hmm_state_method":"past_only_forward_filter_not_smoothing",
        "hmm_fit_scope":"per_fold_training_prefix_only",
        "tested_variants":["base","hmm"],"orders_sent":0,
        "net_profit_idr":None,"profit_factor":None,"historical_news_tested":False,
        "real_tick_execution_tested":False,"selection_approved":False}

def main():
    import polars as pl
    p=argparse.ArgumentParser()
    p.add_argument("--upstream",required=True,type=Path)
    p.add_argument("--csv",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    args=p.parse_args()
    df=pl.read_csv(args.csv,try_parse_dates=True)
    report=compare(df,args.upstream)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf8")
    print("XAUBOT_HMM_WALK_FORWARD",json.dumps(report,separators=(",",":")))
if __name__=="__main__":main()
