"""Explain first-passage breakouts by *predefined, causal* market characteristics.

Exploratory TRAINING-ONLY descriptive stratification (no strategy search, profit,
orders, validation, or holdout). Features are frozen at breakout close:
H1 support/resistance pivot touches and reaction, relative M5 ATR vs the prior
288 CLOSED M5 candles, UTC hour, displacement beyond H1 zone edge / M5 ATR.
Outcome starts on subsequent M1 bar; incomplete/gapped horizons are censored.
"""
import hashlib
import json
from math import sqrt
from pathlib import Path
import numpy as np
import pandas as pd
from support_resistance import build
from support_resistance_breakout import START,END
from support_resistance_breakout_count import count_events,json_numpy_scalar
from support_resistance_first_passage import window_distances,first_passage

HORIZONS=(30,60,120)
PAIRS=((1.5,1.0),(1.5,1.5),(2.0,1.0))
YEARS=("2023","2024","2025")

def bin_of(value, thresholds, names):
    if not np.isfinite(value):
        return "unavailable"
    for lim,name in zip(thresholds,names):
        if value<lim:
            return name
    return names[-1]

def features(m,events):
    """Every breakout feature references its own already-closed M5/H1 bar."""
    frame=m.copy()
    frame["atr_prior_median"]=frame.groupby("segment").atr14.transform(
        lambda s:s.shift(1).rolling(288,min_periods=100).median())
    frame=frame.set_index("decision",verify_integrity=True)
    output=[]
    for e in events:
        ts=pd.Timestamp(e["breakout_time"])
        row=frame.loc[ts]
        is_buy=e["side"].startswith("BUY")
        prefix="hr" if is_buy else "hs"
        touches=float(row[prefix+"touches"])
        reaction=float(row[prefix+"reaction"])
        atr=float(row.atr14)
        prior=float(row.atr_prior_median)
        displacement=(float(row.bid_close)-float(e["zone_level"]))*(
            1 if is_buy else -1)-float(e["zone_half_width"])
        displacement=displacement/atr if np.isfinite(atr) and atr>0 else float("nan")
        ratio=atr/prior if np.isfinite(prior) and prior>0 else float("nan")
        hour=ts.hour
        result={
            "zone_touches":bin_of(touches,(3,5),("2","3-4","5+")),
            "zone_reaction":bin_of(reaction,(1,2),("<1 H1ATR","1-2 H1ATR","2+ H1ATR")),
            "relative_volatility":bin_of(ratio,(.8,1.2),("<0.8 prior","0.8-1.2 prior","1.2+ prior")),
            "utc_period":("00-07 UTC" if hour<8 else
                          "08-12 UTC" if hour<13 else
                          "13-20 UTC" if hour<21 else "21-23 UTC"),
            "breakout_distance":bin_of(displacement,(.25,.5,1.0),
                    ("<0.25 ATR","0.25-0.5 ATR","0.5-1 ATR","1+ ATR")),
            "direction":"BUY" if is_buy else "SELL",
            "momentum":"confirmed" if e["momentum_confirmed"] else "not_confirmed",
            # retest is a later outcome, NOT a feature available at breakout time;
            # it is retained only for descriptive post-event comparison.
            "retest_later":"yes" if e["retest_confirmed"] else "no"
        }
        if displacement < -1e-9:
            raise AssertionError("Breakout displacement cannot be negative")
        output.append(result)
    return output

def wilson(k,n):
    if not n:return None
    z=1.96
    p=k/n
    center=(p+z*z/(2*n))/(1+z*z/n)
    radius=z*sqrt((p*(1-p)+z*z/(4*n))/n)/(1+z*z/n)
    return [round(100*(center-radius),2),round(100*(center+radius),2)]

def aggregate(rows,feature,value,h,comparison):
    selected=[r for r in rows if feature=="all" or r["features"][feature]==value]
    complete=[r for r in selected if r["results"][str(h)] is not None]
    status=[r["results"][str(h)][comparison] for r in complete]
    counts={s:status.count(s) for s in
        ("favorable_first","adverse_first","ambiguous_same_m1","neither")}
    n=len(status);decisive=counts["favorable_first"]+counts["adverse_first"]
    return {"events":len(selected),"complete":n,
        "excluded_incomplete":len(selected)-n,
        **counts,
        "favorable_pct_all_complete":round(100*counts["favorable_first"]/n,2) if n else None,
        "favorable_pct_decisive":round(100*counts["favorable_first"]/decisive,2) if decisive else None,
        "decisive_wilson95_pct":wilson(counts["favorable_first"],decisive),
        "decisive_n":decisive,
        "small_sample":decisive<100,
        "year":{year:{
            "complete":sum(r["results"][str(h)] is not None for r in selected
                           if r["breakout_time"].startswith(year)),
            "favorable":sum(r["results"][str(h)] is not None and
                r["results"][str(h)][comparison]=="favorable_first"
                for r in selected if r["breakout_time"].startswith(year)),
            "adverse":sum(r["results"][str(h)] is not None and
                r["results"][str(h)][comparison]=="adverse_first"
                for r in selected if r["breakout_time"].startswith(year))
            } for year in YEARS}}

def analyze(market,m,events):
    fs=features(m,events)
    by_decision=m.set_index("decision",verify_integrity=True)
    rows=[]
    for e,f in zip(events,fs):
        clock=pd.Timestamp(e["breakout_time"])
        direction=1 if e["side"].startswith("BUY") else -1
        candle=by_decision.loc[clock]
        result={}
        for h in HORIZONS:
            distances=window_distances(
                market,clock,float(candle.bid_close),float(candle.atr14),direction,h)
            result[str(h)]=None if distances is None else {
                f"{t:g}/{a:g}":first_passage(*distances,t,a)["outcome"]
                for t,a in PAIRS}
        rows.append({"breakout_time":e["breakout_time"],"features":f,
                     "results":result})
    return rows

def summarize(rows):
    all_features=["zone_touches","zone_reaction","relative_volatility",
                  "utc_period","breakout_distance","direction","momentum",
                  "retest_later"]
    groups={"all":{"all":{}}}
    for name in all_features:
        values=sorted(set(r["features"][name] for r in rows))
        groups[name]={v:{} for v in values}
    for name,levels in groups.items():
        for value in levels:
            for h in HORIZONS:
                levels[value][str(h)]={}
                for t,a in PAIRS:
                    key=f"{t:g}/{a:g}"
                    levels[value][str(h)][key]=aggregate(rows,name,value,h,key)
    return groups

def main():
    files=[Path("input")/f"{y}.parquet" for y in (2023,2024,2025)]
    market=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    market=market.loc[(market.index>=START)&(market.index<END)]
    if market.index.has_duplicates or len(market)<500000 or market.index.tz is None:
        raise ValueError("Invalid training market data")
    _,m=build(market,return_context=True)
    events=count_events(m)
    if len(events)!=2477:
        raise AssertionError(f"Event baseline unexpectedly changed: {len(events)}")
    rows=analyze(market,m,events)
    summary=summarize(rows)
    report={
        "training_only":True,"symbol":"XAUUSD",
        "validation_evaluated":False,"holdout_evaluated":False,
        "no_profit_or_trading":True,
        "analysis_type":"exploratory, predefined one-variable-at-a-time strata",
        "multiple_comparisons":"No correction; descriptive only; subgroup differences are not proof of a tradable edge",
        "time": "UTC fixed windows, not actual DST-adjusted exchanges",
        "year_2025":"January-April 2025 only",
        "relative_volatility":"M5 ATR14 divided by median of prior 288 closed M5 ATR14 values (min 100), shifted one bar",
        "breakout_distance":"directional M5 close beyond outer H1 zone edge, divided by M5 ATR14",
        "zone_reaction":"existing H1 pivot reaction expressed in H1 ATR units",
        "source":"Dukascopy bid OHLC M1 proxy; exact complete windows only",
        "horizons_minutes":HORIZONS,"target_adverse_atr_pairs":PAIRS,
        "source_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        "summary":summary,
        "events":rows
    }
    Path("breakout-feature-strata.json").write_text(json.dumps(
        report,indent=2,allow_nan=False,default=json_numpy_scalar)+"\n")
    for name,levels in summary.items():
        for level,metrics in levels.items():
            r=metrics["60"]["1.5/1"]
            print("FEATURE_RESULT",json.dumps({
                "feature":name,"bin":level,"n":r["complete"],
                "decisive":r["decisive_n"],"favorable":r["favorable_first"],
                "adverse":r["adverse_first"],
                "ambiguous":r["ambiguous_same_m1"],"neither":r["neither"],
                "favorable_pct_decisive":r["favorable_pct_decisive"],
                "wilson95":r["decisive_wilson95_pct"],"years":r["year"]}),flush=True)
    print("FEATURE_STRATA_COMPLETE",len(rows),flush=True)

if __name__=="__main__":
    main()
