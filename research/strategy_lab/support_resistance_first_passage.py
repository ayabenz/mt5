"""First-passage analysis of causal XAUUSD M5 breakout and retest events.

No trades, P&L, optimization, or holdout. Every cell compares a favorable
distance (+target ATR) against an adverse distance (-barrier ATR), observed
AFTER its own fully closed M5 signal candle. A hit in the same M1 bar on
both sides is ambiguous; absent/minute-gap horizons are excluded.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from support_resistance import build
from support_resistance_breakout import START, END
from support_resistance_breakout_count import count_events, json_numpy_scalar

HORIZONS=(15,30,60,120)
FAVORABLE=(0.5,1.0,1.5,2.0)
ADVERSE=(0.5,1.0,1.5,2.0)
GROUPS=("all","BUY","SELL","retest_confirmed","no_retest",
        "momentum_confirmed","no_momentum","momentum_and_retest",
        "2023","2024","2025-JanApr")

def window_distances(market,clock,price,atr,direction,horizon):
    """Return future M1 favorable/adverse distances in units of frozen M5 ATR.

    Data must include exactly one M1 candle for each minute beginning at the
    end of the last closed signal candle. Missing horizons are censored.
    """
    if direction not in (-1,1) or not np.isfinite(price) or not np.isfinite(atr) or atr<=0:
        return None
    i=market.index.searchsorted(clock)
    j=i+horizon
    if j>len(market):
        return None
    minute=market.iloc[i:j]
    if (minute.index[0]!=clock or
        minute.index[-1]!=clock+pd.Timedelta(minutes=horizon-1) or
        not minute.index.to_series().diff().iloc[1:].eq(pd.Timedelta(minutes=1)).all()):
        return None
    hi=minute.bid_high.to_numpy()
    lo=minute.bid_low.to_numpy()
    if not np.isfinite(hi).all() or not np.isfinite(lo).all():
        return None
    if direction==1:
        return (hi-price)/atr,(price-lo)/atr
    return (price-lo)/atr,(hi-price)/atr

def first_passage(favorable,adverse,target,barrier):
    """Use earliest M1 high/low threshold; same-M1 order is unknown."""
    if target<=0 or barrier<=0:raise ValueError("Distances must be positive")
    fav=np.flatnonzero(favorable>=target)
    adv=np.flatnonzero(adverse>=barrier)
    f=int(fav[0]) if len(fav) else None
    a=int(adv[0]) if len(adv) else None
    status=("neither" if f is None and a is None else
            "adverse_first" if f is None else
            "favorable_first" if a is None else
            "ambiguous_same_m1" if f==a else
            "favorable_first" if f<a else "adverse_first")
    return {"outcome":status,"minutes_to_first_favorable":None if f is None else f+1,
            "minutes_to_first_adverse":None if a is None else a+1}

def groups_for(e):
    g=["all","BUY" if e["side"].startswith("BUY") else "SELL",
       "retest_confirmed" if e["retest_confirmed"] else "no_retest",
       "momentum_confirmed" if e["momentum_confirmed"] else "no_momentum",
       e["breakout_time"][:4] if e["breakout_time"][:4]!="2025" else "2025-JanApr"]
    if e["retest_confirmed"] and e["momentum_confirmed"]:
        g.append("momentum_and_retest")
    return g

def analyze(market,m,events):
    """Return one pair of independent clocks per event, with 4x4 passage grids."""
    if market.index.has_duplicates or not market.index.is_monotonic_increasing:
        raise ValueError("Market index invalid")
    bar=m.set_index("decision",verify_integrity=True)
    events_out=[]
    for e in events:
        clock=pd.Timestamp(e["breakout_time"])
        direction=1 if e["side"].startswith("BUY") else -1
        clocks={"breakout":clock}
        if e["retest_confirmed"]:
            rt=pd.Timestamp(e["retest_time"])
            if rt<=clock:
                raise ValueError("Retest cannot precede breakout")
            clocks["retest"]=rt
        entry={"breakout_time":e["breakout_time"],"side":e["side"],
               "momentum_confirmed":bool(e["momentum_confirmed"]),
               "retest_confirmed":bool(e["retest_confirmed"]),
               "retest_time":e["retest_time"],"results":{}}
        for label,t in clocks.items():
            if t not in bar.index:
                raise ValueError("Decision candle unavailable")
            row=bar.loc[t]
            result={}
            for horizon in HORIZONS:
                distances=window_distances(market,t,float(row.bid_close),float(row.atr14),
                                           direction,horizon)
                if distances is None:
                    result[str(horizon)]=None
                else:
                    favorable,adverse=distances
                    result[str(horizon)]={
                        f"{target:g}/{barrier:g}":
                        first_passage(favorable,adverse,target,barrier)
                        for target in FAVORABLE for barrier in ADVERSE}
            entry["results"][label]=result
        events_out.append(entry)
    return events_out

def summarize(rows):
    out={}
    for g in GROUPS:
        matching=[e for e in rows if g in groups_for(e)]
        out[g]={"event_count":len(matching),"origins":{}}
        for origin in ("breakout","retest"):
            eligible=[e for e in matching if origin in e["results"]]
            period={}
            for horizon in HORIZONS:
                valid=[e["results"][origin][str(horizon)]
                       for e in eligible if e["results"][origin][str(horizon)] is not None]
                pairs={}
                for t in FAVORABLE:
                    for b in ADVERSE:
                        key=f"{t:g}/{b:g}"
                        status=[x[key]["outcome"] for x in valid]
                        counts={s:status.count(s) for s in
                            ("favorable_first","adverse_first","ambiguous_same_m1","neither")}
                        n=len(status)
                        decisive=counts["favorable_first"]+counts["adverse_first"]
                        times=[x[key]["minutes_to_first_favorable"] for x in valid
                               if x[key]["outcome"]=="favorable_first"]
                        counts.update({"n_complete":n,
                            "favorable_pct_of_complete":round(100*counts["favorable_first"]/n,2) if n else None,
                            "favorable_pct_of_decisive":round(100*counts["favorable_first"]/decisive,2) if decisive else None,
                            "median_minutes_if_favorable_first":float(np.median(times)) if times else None})
                        if sum(counts[s] for s in
                               ("favorable_first","adverse_first","ambiguous_same_m1","neither"))!=n:
                            raise AssertionError("Nonexclusive passage outcome")
                        pairs[key]=counts
                period[str(horizon)]={"eligible":len(valid),
                    "excluded_incomplete":len(eligible)-len(valid),
                    "pairs":pairs}
            out[g]["origins"][origin]=period
    return out

def main():
    paths=[Path("input")/f"{y}.parquet" for y in (2023,2024,2025)]
    market=pd.concat([pd.read_parquet(p) for p in paths]).sort_index()
    market=market.loc[(market.index>=START)&(market.index<END)]
    if len(market)<500000 or market.index.has_duplicates or market.index.tz is None:
        raise ValueError("Invalid/incomplete training dataset")
    _,m=build(market,return_context=True)
    events=count_events(m)
    if len(events)!=2477:
        raise AssertionError(f"Unexpected breakout event count: {len(events)}")
    detail=analyze(market,m,events)
    report={"symbol":"XAUUSD","training_only":True,
        "period_start":START.isoformat(),"period_end_exclusive":END.isoformat(),
        "validation_evaluated":False,"holdout_evaluated":False,
        "no_trading_or_profit_simulation":True,
        "market_proxy":"Dukascopy bid M1 OHLC (not executable tick/order fills)",
        "reference_price":"bid close of completed M5 breakout/retest candle",
        "atr_reference":"ATR14 of same completed M5 event candle, frozen for the horizon",
        "future_candle_rule":"M1 bars starting at decision close; exact consecutive minutes required",
        "same_m1_hit":"ambiguous_same_m1; not credited as a win",
        "denominator":"complete horizon observations only, including neither",
        "target_atr":FAVORABLE,"adverse_atr":ADVERSE,"horizon_minutes":HORIZONS,
        "source_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        "summary":summarize(detail),"events":detail}
    Path("breakout-first-passage-report.json").write_text(
        json.dumps(report,allow_nan=False,indent=2,default=json_numpy_scalar)+"\n")
    for g in ("all","retest_confirmed","momentum_confirmed","2023","2024","2025-JanApr"):
        o=report["summary"][g]
        short={"group":g,"events":o["event_count"],"observations":{}}
        for origin in ("breakout","retest"):
            short["observations"][origin]={}
            for h in ("15","30","60","120"):
                v=o["origins"][origin][h]
                short["observations"][origin][h]={
                    "eligible":v["eligible"],
                    "excluded":v["excluded_incomplete"],
                    "plus_1_5_minus_1":v["pairs"]["1.5/1"],
                    "plus_2_minus_1":v["pairs"]["2/1"],
                    "plus_1_5_minus_1_5":v["pairs"]["1.5/1.5"]}
        print("FIRST_PASSAGE_RESULT",g,json.dumps(short,allow_nan=False),flush=True)
    print("FIRST_PASSAGE_COMPLETE",len(detail),flush=True)

if __name__=="__main__":
    main()
