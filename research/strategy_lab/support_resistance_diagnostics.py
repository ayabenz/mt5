"""SR training-only forensic diagnostics and chronological walk-forward folds.

Never evaluate validation/holdout. Baseline and both candidate signal code
come from the same frozen training source; chronological folds are reporting
slices, not optimization or independent OOS validation.
"""
import json
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from backtest_v3 import signals, simulate
from support_resistance import build
from support_resistance_v2 import make_signals, START, END

FOLDS=(
    ("2023", "2023-01-01", "2024-01-01"),
    ("2024", "2024-01-01", "2025-01-01"),
    ("2025-JanApr", "2025-01-01", "2025-05-01"),
)
CANDIDATES=("SR-00","SR-05","SR-06","SR-07","SR-11","SR-13")

def stop_distance_audit(frame, entry):
    """Proxy audit uses first available M1 bid/ask OPEN, same as execution."""
    events=entry.loc[entry.signal.ne(0)].copy()
    quotes=frame[["bid_open","ask_open"]].reindex(events.index)
    direction=events.signal.to_numpy()
    e=np.where(direction==1,quotes.ask_open.to_numpy(),quotes.bid_open.to_numpy()) + direction*.05
    atr=events.atr14.to_numpy()
    stop=events.sr_sl_price.to_numpy()
    distance=(e-stop)*direction
    spread=(quotes.ask_open-quotes.bid_open).to_numpy()
    finite=np.isfinite(distance)&np.isfinite(atr)&(atr>0)
    bins={"nonfinite":int((~finite).sum()),
          "too_near_lt_0_25atr":int((finite&(distance<.25*atr)).sum()),
          "valid_0_25_to_4atr":int((finite&(distance>=.25*atr)&(distance<=4*atr)).sum()),
          "too_far_gt_4atr":int((finite&(distance>4*atr)).sum()),
          "spread_gt_0_50":int((spread>.50).sum()),
          "spread_nonfinite":int((~np.isfinite(spread)).sum())}
    vals=distance[finite]/atr[finite]
    bins["stop_distance_atr_quantiles"]={
        str(p):float(np.quantile(vals,p)) for p in (.1,.25,.5,.75,.9,.99)
    } if len(vals) else {}
    return bins

def filter_diagnosis(m,entries):
    result={}
    for d,side in ((1,"s"),(-1,"r")):
        level=m["h"+side+"level"]
        width=.25*m.hatr
        close=m.bid_close
        edge=m.bid_low if d==1 else m.bid_high
        bounce=((edge-level).abs()<=width)&((close-level)*d>width)&((close-m.bid_open)*d>0)
        other=m["hrlevel" if d==1 else "hslevel"]
        room=((other-close)*d>=2.25*m.atr14)|other.isna()
        confluence=(m["f"+side+"level"]-level).abs()<=width+.25*m.fatr
        confirm=(m["m"+side+"level"]-level).abs()<=width+.25*m.matr
        momentum=m.rsi14.between(52,70) if d==1 else m.rsi14.between(30,48)
        score=(20*np.minimum(m["h"+side+"touches"]/3,1)
             +25*np.minimum(m["h"+side+"reaction"]/2,1)
             +10*confluence+10*confirm+10+10*momentum)
        quality=bounce&room&(score>=70)
        direction_filter=(m.htrend==d)&(m.ftrend==d)
        separation=((m.ema20-m.ema50)*d)>=.15*m.atr14
        candidates={
            "zone_present":level.notna(),
            "bounce":bounce,
            "bounce_and_room":bounce&room,
            "quality_score":quality,
            "quality_h1_h4_trend":quality&direction_filter,
            "quality_h1_h4_m5_trend":quality&direction_filter&separation
        }
        result["BUY" if d==1 else "SELL"]={
            k:int(v.fillna(False).sum()) for k,v in candidates.items()}
    return result

def safe_metrics(r):
    return {k:r.get(k) for k in ("trades","profit_factor","net_closed_pnl_idr",
        "max_equity_drawdown_estimate","halted_by_total_dd","eligible_signals",
        "rejected","win_rate")}

def main():
    files=[Path("input")/f"{year}.parquet" for year in (2023,2024,2025)]
    for f in files:
        if not f.is_file():raise FileNotFoundError(f)
    frame=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    frame=frame.loc[(frame.index>=START)&(frame.index<END)]
    if len(frame)<500000 or frame.index.has_duplicates or frame.index.tz is None:
        raise ValueError("Invalid training market data")
    _,m=build(frame,return_context=True)
    entries={"SR-00":signals(frame),**make_signals(m)}
    result={
        "training_only":True,"validation_evaluated":False,"holdout_evaluated":False,
        "source_hashes":{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
        "note":"Independent within-training calendar resets; no parameter search or promotion.",
        "sr06_stop_distance_diagnosis":stop_distance_audit(frame,entries["SR-06"]),
        "sr11_filter_attrition":filter_diagnosis(m,entries),
        "folds":{}
    }
    output=Path("sr-diagnostics.json")
    output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("SR_CAUSE_STOP",json.dumps(result["sr06_stop_distance_diagnosis"]),flush=True)
    print("SR_CAUSE_TREND",json.dumps(result["sr11_filter_attrition"]),flush=True)
    for label,start,end in FOLDS:
        lo=pd.Timestamp(start,tz="UTC");hi=pd.Timestamp(end,tz="UTC")
        part=frame.loc[(frame.index>=lo)&(frame.index<hi)]
        if len(part)<1000:raise ValueError(f"Missing training fold {label}")
        result["folds"][label]={}
        for name in CANDIDATES:
            e=entries[name].loc[(entries[name].index>=lo)&(entries[name].index<hi)]
            if e.empty:raise ValueError(f"Empty signals for {label}")
            normal=simulate(part,e,3.5,.05,risk=.01,daily_dd_limit=.03)
            shadow=simulate(part,e,3.5,.05,risk=.001,diagnostic_only=True,
                            daily_dd_limit=.03)
            result["folds"][label][name]={
                "signals":int(e.signal.ne(0).sum()),
                "normal":safe_metrics(normal),
                "shadow":safe_metrics(shadow)}
            print("SR_FOLD",label,name,json.dumps(result["folds"][label][name]),flush=True)
            output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":
    main()
