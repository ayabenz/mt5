#!/usr/bin/env python3
"""XAUBot pinned feature + XGBoost time-split research. NO MT5, NO ORDERS."""
import argparse,hashlib,importlib.util,json,math
from pathlib import Path
from datetime import datetime,timedelta,timezone
SHA="10301c8665443d2b83569840df65de49b6890cbe"
FEATURES=["rsi","atr_percent","macd","macd_histogram","bb_width","bb_percent_b","returns_1","returns_5","returns_20","volatility_20","normalized_range","volume_ratio"]
def verify(df):
    req={"time","open","high","low","close","volume"}
    if not req.issubset(df.columns) or df.height<300:raise ValueError("Need >=300 closed OHLCV bars")
    t=df["time"].to_list()
    if not all(isinstance(x,datetime) for x in t):raise ValueError("Datetime timestamp required")
    if any(y<=x or (y-x).total_seconds()%300!=0 for x,y in zip(t,t[1:])):raise ValueError("Non-monotonic/misaligned 5m bars")
    # Closed bars can skip weekends/holidays/session gaps. These are boundaries,
    # not synthetic zeros; labels must NOT jump over them.
    for col in ["open","high","low","close","volume"]:
        if not all(isinstance(x,(int,float)) and math.isfinite(x) for x in df[col]):raise ValueError("Nonfinite OHLCV")
    if not all(l>0 and l<=min(o,c)<=max(o,c)<=h and v>0 for o,h,l,c,v in zip(df["open"],df["high"],df["low"],df["close"],df["volume"])):raise ValueError("OHLCV inconsistency")
def segments(df):
    """Time intervals split at every missing M5 candle, never forward-filled."""
    t=df["time"].to_list()
    ids=[0]
    for a,b in zip(t,t[1:]):
        ids.append(ids[-1]+int(b-a!=timedelta(minutes=5)))
    return ids

def engineer(df,upstream):
    import polars as pl
    verify(df)
    src=upstream/"src"/"feature_eng.py"
    if not src.is_file():raise FileNotFoundError(src)
    spec=importlib.util.spec_from_file_location("xaubot_pinned_features",src)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    ids=segments(df);chunks=[]
    start=0
    for stop in range(1,df.height+1):
        if stop==df.height or ids[stop]!=ids[start]:
            batch=df.slice(start,stop-start)
            # Compute features even on short, INCOMPLETE segments. A minimum
            # segment-length gate would use future segment length and leak.
            # Rolling indicators naturally yield nulls until warmed up.
            result=mod.FeatureEngineer().calculate_all(batch,include_ml_features=True)
            if not set(FEATURES).issubset(result.columns):raise ValueError("Upstream feature contract changed")
            chunks.append(result.select(["time","close",*FEATURES]))
            start=stop
    return pl.concat(chunks,how="vertical")

def causal_check(df,upstream):
    import numpy as np
    full=engineer(df,upstream)
    for i in [320,400,480]:
        if i>=df.height:continue
        part=engineer(df.head(i+1),upstream)
        for name in FEATURES:
            a,b=full[name][i],part[name][-1]
            if a is None and b is None:continue
            if a is None or b is None or not np.isclose(a,b,rtol=1e-7,atol=1e-9,equal_nan=True):
                raise AssertionError(f"Lookahead at row {i} feature {name}")
    return full
def synthetic(n=520):
    import numpy as np,polars as pl
    rng=np.random.default_rng(41);close=2100+np.cumsum(rng.normal(0,0.6,n))
    op=np.r_[2100,close[:-1]]
    return pl.DataFrame({"time":[datetime(2024,1,1,tzinfo=timezone.utc)+timedelta(minutes=5*i) for i in range(n)],
        "open":op,"high":np.maximum(op,close)+0.5,"low":np.minimum(op,close)-0.5,
        "close":close,"volume":rng.integers(10,250,n)})
def evaluate(df):
    import numpy as np
    from xgboost import XGBClassifier
    n=df.height;horizon=5;split=int(0.7*n);gap=horizon
    ids=np.asarray(segments(df),dtype=int)
    indices=np.arange(n-horizon)
    same_segment=(ids[indices]==ids[indices+horizon])
    X=np.asarray(df.select(FEATURES).to_numpy(),dtype=float)
    valid=np.isfinite(X[indices]).all(axis=1)&same_segment
    tr=indices[(indices>=60)&(indices<split-gap)&valid]
    te=indices[(indices>=split)&valid]
    if len(tr)<100 or len(te)<40:raise ValueError("Insufficient valid time-split labels within market sessions")
    close=np.asarray(df["close"].to_numpy())
    y=(close[horizon:]>close[:-horizon]).astype(int)
    if len(set(y[tr]))<2 or len(set(y[te]))<2:raise ValueError("Single-class data")
    model=XGBClassifier(n_estimators=35,max_depth=2,learning_rate=0.05,random_state=41,
        objective="binary:logistic",eval_metric="logloss",n_jobs=2,tree_method="hist")
    model.fit(X[tr],y[tr]);prob=model.predict_proba(X[te])[:,1]
    # Majority baseline is chosen from TRAINING labels only, never the test set.
    majority=int(np.mean(y[tr])>=0.5)
    model_accuracy=float(np.mean((prob>=0.5)==y[te]))
    naive_accuracy=float(np.mean(y[te]==majority))
    brier=float(np.mean((prob-y[te])**2))
    return {"rows":n,"market_segments":int(ids[-1]+1),
        "gaps_observed":int(ids[-1]),"labels_crossing_gaps":0,
        "train_rows":len(tr),"test_rows":len(te),"purge_bars":gap,"forecast_horizon":horizon,
        "classification_accuracy":round(model_accuracy,6),
        "training_positive_rate":round(float(np.mean(y[tr])),6),
        "test_positive_rate":round(float(np.mean(y[te])),6),
        "majority_training_class":majority,
        "majority_baseline_accuracy":round(naive_accuracy,6),
        "accuracy_vs_majority":round(model_accuracy-naive_accuracy,6),
        "brier_score":round(brier,6),
        "trades_executed":0,"profit_factor":None,"net_profit_idr":None,
        "news_tested":False,"real_tick_execution_tested":False,"upstream_sha":SHA}
def main():
    import polars as pl
    p=argparse.ArgumentParser();p.add_argument("--upstream",type=Path,required=True)
    p.add_argument("--synthetic-smoke",action="store_true");p.add_argument("--csv",type=Path)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    if a.synthetic_smoke==bool(a.csv):p.error("Choose exactly one data mode")
    bars=synthetic() if a.synthetic_smoke else pl.read_csv(a.csv,try_parse_dates=True)
    features=causal_check(bars,a.upstream);result=evaluate(features)
    result["source_type"]="SYNTHETIC_SMOKE_NOT_PERFORMANCE" if a.synthetic_smoke else "CSV_UNVERIFIED_FOR_EXECUTION"
    if a.csv:result["source_sha256"]=hashlib.sha256(a.csv.read_bytes()).hexdigest()
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf8")
    print("XAUBOT_RESEARCH_RESULT",json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
