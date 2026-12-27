"""Outcome analysis of distinct causal S/R breakout events (no trades, no P&L).

Two separate observation clocks:
  breakout: after the completed breakout M5 candle;
  retest: after the completed retest M5 candle (only confirmed subset).
Future prices come from M1 BID OHLC and are never used to produce the signal.
Gaps or truncated horizons are excluded from denominators, not treated as fails.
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
TARGETS=(0.5,1.0,1.5,2.0)
GROUPS=("all","buy","sell","momentum","no_momentum","retest","no_retest",
        "momentum_and_retest","2023","2024","2025-JanApr")

def future_observation(market, clock, close, atr, direction, zone, width, horizon):
    """Observe exactly horizon consecutive minute bars beginning at clock.

    At M5 decision time T the last completed bar ends at T; only M1 rows
    timestamped T ... T+horizon-1min are permitted. BID prices are proxies,
    not executable ask/stop/TP fills. Intraminute ordering is unknown.
    """
    if not np.isfinite(close) or not np.isfinite(atr) or atr<=0:
        return None
    start=market.index.searchsorted(clock)
    end=start+horizon
    if end>len(market):
        return None
    window=market.iloc[start:end]
    if (window.index[0]!=clock or
        window.index[-1]!=clock+pd.Timedelta(minutes=horizon-1) or
        not (window.index.to_series().diff().iloc[1:]==pd.Timedelta(minutes=1)).all()):
        return None
    high=window.bid_high.to_numpy()
    low=window.bid_low.to_numpy()
    last_close=window.bid_close.to_numpy()
    if (not np.isfinite(high).all() or not np.isfinite(low).all()
        or not np.isfinite(last_close).all()):
        return None
    favorable=(high-close) if direction==1 else (close-low)
    adverse=(close-low) if direction==1 else (high-close)
    mfe=float(np.max(favorable)/atr)
    mae=float(np.max(adverse)/atr)
    result={
        "mfe_atr":round(mfe,6),"mae_atr":round(mae,6),
        "ending_close_move_atr":round(float((last_close[-1]-close)*direction/atr),6),
        "zone_reversal":bool(np.any(
            last_close<(zone-width) if direction==1
            else last_close>(zone+width))),
        "targets":{}
    }
    for threshold in TARGETS:
        favorable_hit=np.flatnonzero(favorable>=threshold*atr)
        adverse_hit=np.flatnonzero(adverse>=threshold*atr)
        f=int(favorable_hit[0]) if len(favorable_hit) else None
        a=int(adverse_hit[0]) if len(adverse_hit) else None
        order=("neither" if f is None and a is None else
               "adverse_first" if f is None else
               "favorable_first" if a is None else
               "ambiguous_same_m1" if f==a else
               "favorable_first" if f<a else "adverse_first")
        result["targets"][str(threshold)]={
            "favorable_reached":f is not None,
            "adverse_reached":a is not None,
            "minutes_to_favorable":None if f is None else f+1,
            "first_passage":order}
    return result

def analyze(market,m,events):
    """Every event has one breakout origin; confirmed retests have second origin."""
    if not market.index.is_monotonic_increasing or market.index.has_duplicates:
        raise ValueError("Market timestamps must be strictly increasing")
    by_decision=m.set_index("decision",verify_integrity=True)
    output=[]
    for event in events:
        breakout_time=pd.Timestamp(event["breakout_time"])
        if breakout_time not in by_decision.index:
            raise ValueError("Missing source breakout decision")
        is_buy=event["side"].startswith("BUY")
        d=1 if is_buy else -1
        base=by_decision.loc[breakout_time]
        row={**event,"breakout_atr14":float(base.atr14),"observations":{}}
        origins=[("breakout",breakout_time)]
        if event["retest_confirmed"]:
            rt=pd.Timestamp(event["retest_time"])
            if rt<=breakout_time or rt not in by_decision.index:
                raise ValueError("Invalid retest clock")
            origins.append(("retest",rt))
        for label,clock in origins:
            candle=by_decision.loc[clock]
            snap={
                str(horizon):future_observation(
                    market,clock,float(candle.bid_close),float(candle.atr14),d,
                    float(event["zone_level"]),float(event["zone_half_width"]),horizon)
                for horizon in HORIZONS
            }
            row["observations"][label]=snap
        output.append(row)
    return output

def belonging(row,group):
    if group=="all":return True
    if group=="buy":return row["side"].startswith("BUY")
    if group=="sell":return row["side"].startswith("SELL")
    if group=="momentum":return row["momentum_confirmed"]
    if group=="no_momentum":return not row["momentum_confirmed"]
    if group=="retest":return row["retest_confirmed"]
    if group=="no_retest":return not row["retest_confirmed"]
    if group=="momentum_and_retest":
        return row["momentum_confirmed"] and row["retest_confirmed"]
    return row["breakout_time"].startswith(group[:4])

def summarize(rows):
    summary={}
    for group in GROUPS:
        subset=[r for r in rows if belonging(r,group)]
        summary[group]={"events":len(subset),"clocks":{}}
        for origin in ("breakout","retest"):
            horizons={}
            for horizon in HORIZONS:
                valid=[r["observations"][origin].get(str(horizon))
                    for r in subset if origin in r["observations"] and
                    r["observations"][origin].get(str(horizon)) is not None]
                item={"eligible":len(valid),
                    "excluded_incomplete":sum(
                        origin in r["observations"] and
                        r["observations"][origin].get(str(horizon)) is None for r in subset),
                    "mfe_atr_median":(float(np.median([o["mfe_atr"] for o in valid]))
                        if valid else None),
                    "mae_atr_median":(float(np.median([o["mae_atr"] for o in valid]))
                        if valid else None),
                    "median_ending_close_move_atr":(
                        float(np.median([o["ending_close_move_atr"] for o in valid]))
                        if valid else None),
                    "zone_reversal":sum(o["zone_reversal"] for o in valid),
                    "thresholds":{}}
                for threshold in TARGETS:
                    v=[o["targets"][str(threshold)] for o in valid]
                    counts={label:sum(x["first_passage"]==label for x in v)
                        for label in ("favorable_first","adverse_first",
                                      "ambiguous_same_m1","neither")}
                    counts["favorable_reached"]=sum(x["favorable_reached"] for x in v)
                    counts["adverse_reached"]=sum(x["adverse_reached"] for x in v)
                    times=[x["minutes_to_favorable"] for x in v
                           if x["minutes_to_favorable"] is not None]
                    counts["median_minutes_to_favorable"]=(
                        float(np.median(times)) if times else None)
                    item["thresholds"][str(threshold)]=counts
                horizons[str(horizon)]=item
            summary[group]["clocks"][origin]=horizons
    return summary

def main():
    files=[Path("input")/f"{y}.parquet" for y in (2023,2024,2025)]
    for f in files:
        if not f.is_file():
            raise FileNotFoundError(f)
    market=pd.concat([pd.read_parquet(f) for f in files]).sort_index()
    market=market.loc[(market.index>=START)&(market.index<END)]
    if len(market)<500000 or market.index.has_duplicates or market.index.tz is None:
        raise ValueError("Insufficient training market data")
    _,m=build(market,return_context=True)
    events=count_events(m)
    if len(events)!=2477:
        raise AssertionError(f"Breakout event baseline changed: {len(events)} != 2477")
    rows=analyze(market,m,events)
    report={
        "symbol":"XAUUSD","window_start":START.isoformat(),
        "window_end_exclusive":END.isoformat(),
        "training_only":True,"validation_evaluated":False,
        "untouched_holdout_evaluated":False,
        "no_trading_or_profit_model":True,
        "method":"M1 bid OHLC, no forward information used to detect events",
        "breakout_clock":"end of completed M5 breakout candle",
        "retest_clock":"end of later completed M5 retest candle",
        "atr_reference":"ATR14 from most recently completed M5 candle at observation clock",
        "gap_rule":"require every M1 bar in each horizon; exclude incomplete",
        "first_passage_rule":"same M1 favorable/adverse threshold hit => ambiguous",
        "no_price_path_parity":True,
        "horizons_minutes":HORIZONS,"thresholds_atr":TARGETS,
        "source_hashes":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        "summary":summarize(rows),"events":rows}
    path=Path("breakout-outcome-report.json")
    path.write_text(json.dumps(report,indent=2,allow_nan=False,default=json_numpy_scalar)+"\n")
    for group in ("all","retest","momentum","2023","2024","2025-JanApr"):
        print("BREAKOUT_OUTCOME",group,json.dumps(report["summary"][group]),flush=True)
    print("BREAKOUT_OUTCOME_COMPLETE",len(rows),flush=True)

if __name__=="__main__":
    main()
