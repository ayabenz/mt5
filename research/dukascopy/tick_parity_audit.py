#!/usr/bin/env python3
"""Dukascopy tick-vs-M1 price audit; training dates only, never use as strategy optimization.

Each tick carries simultaneous ask/bid prices. This module quantifies M1 OHLC
reconstruction, spread, and first-touch ordering for illustrative stop/take
barriers. It does NOT claim real order fills or MT5 broker parity.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

MIN = pd.Timedelta(minutes=1)


def normalize_ticks(csv, start, end):
    raw = pd.read_csv(csv)
    expected = {"timestamp", "askPrice", "bidPrice"}
    if not expected.issubset(raw.columns):
        raise ValueError(f"Invalid tick CSV fields: {expected-set(raw.columns)}")
    if raw.empty:
        raise ValueError("Empty tick input")
    times = pd.to_datetime(raw.timestamp, utc=True, unit="ms", errors="raise")
    if times.isna().any() or not times.is_monotonic_increasing:
        raise ValueError("Invalid or unsorted tick timestamps")
    if (times < start).any() or (times >= end).any():
        raise ValueError("Tick data outside frozen training window")
    prices = raw[["askPrice", "bidPrice"]].astype(float)
    if not np.isfinite(prices.to_numpy()).all():
        raise ValueError("NaN or inf quote")
    if (prices.bidPrice <= 0).any() or (prices.askPrice < prices.bidPrice).any():
        raise ValueError("Invalid/crossed Bid/Ask")
    prices.index = pd.DatetimeIndex(times)
    return prices


def reconstructed_ohlc(ticks):
    by = ticks.resample("1min", label="left", closed="left")
    return by.agg({
        "bidPrice": ["first", "max", "min", "last", "count"],
        "askPrice": ["first", "max", "min", "last"]
    })


def compare_bars(ticks, source, tolerance=.011):
    """M1 tick reconstructed timestamps versus stored Dukascopy candle inputs."""
    agg = reconstructed_ohlc(ticks)
    agg.columns = ["bid_open","bid_high","bid_low","bid_close","tick_count",
                   "ask_open","ask_high","ask_low","ask_close"]
    agg=agg.loc[agg.tick_count.gt(0)]
    common = agg.index.intersection(source.index)
    if len(common) < 10:
        raise ValueError("Insufficient matched M1 periods")
    d = (agg.loc[common,["bid_open","bid_high","bid_low","bid_close",
                         "ask_open","ask_high","ask_low","ask_close"]] -
         source.loc[common,["bid_open","bid_high","bid_low","bid_close",
                            "ask_open","ask_high","ask_low","ask_close"]]).abs()
    spread = ticks.askPrice-ticks.bidPrice
    return {
        "m1_tick_minutes":len(agg),
        "m1_source_minutes":len(source),
        "m1_matched_minutes":len(common),
        "source_only_minutes":len(source.index.difference(agg.index)),
        "tick_only_minutes":len(agg.index.difference(source.index)),
        "per_field_max_abs_difference":{k:round(float(v),8) for k,v in d.max().items()},
        "any_field_mismatch_gt_tolerance_minutes":int(d.gt(tolerance).any(axis=1).sum()),
        "tolerance_usd_per_oz":tolerance,
        "spread_ticks":{"min":float(spread.min()),"median":float(spread.median()),
                        "p95":float(spread.quantile(.95)),"max":float(spread.max())},
        "ticks_per_m1":{"min":int(agg.tick_count.min()),
                        "median":float(agg.tick_count.median()),
                        "p95":float(agg.tick_count.quantile(.95)),
                        "max":int(agg.tick_count.max())}
    }


def first_touch(ticks, ts, direction, stop, take):
    """Return first tick event in ONE M1 candle; no arbitrary OHLC SL-first."""
    minute=ticks.loc[(ticks.index >= ts)&(ticks.index < ts+MIN)]
    if minute.empty:
        return "no_ticks"
    px = minute.bidPrice if direction == 1 else minute.askPrice
    if direction == 1:
        s = px.le(stop)
        t = px.ge(take)
    else:
        s = px.ge(stop)
        t = px.le(take)
    events=np.flatnonzero((s|t).to_numpy())
    if len(events)==0:
        return "none"
    k=events[0]
    return "stop" if bool(s.iloc[k]) else "take"


def ambiguity_audit(ticks, source, bracket=1.0, max_minutes=10000):
    """Illustrative fixed $/oz barriers at first tick, each direction, per M1.

    Restrict to at most max_minutes to bound runtime; never report these
    as real backtested trades because entries are synthetic.
    """
    sampled = ticks.groupby(ticks.index.floor("1min"), sort=True)
    both_touch=0
    stop_first=0
    take_first=0
    examined=0
    for minute, group in sampled:
        if minute not in source.index:
            continue
        for direction in (1,-1):
            entry=float(group.askPrice.iloc[0] if direction==1 else group.bidPrice.iloc[0])
            stop=entry-direction*bracket
            take=entry+direction*bracket
            side=group.bidPrice if direction==1 else group.askPrice
            hit_stop=side.le(stop).any() if direction==1 else side.ge(stop).any()
            hit_take=side.ge(take).any() if direction==1 else side.le(take).any()
            if hit_stop and hit_take:
                both_touch+=1
                outcome=first_touch(group,minute,direction,stop,take)
                stop_first+=int(outcome=="stop")
                take_first+=int(outcome=="take")
        examined+=1
        if examined>=max_minutes:
            break
    return {"synthetic_bracket_usd_per_oz":bracket,
            "minutes_examined":examined,
            "synthetic_directional_cases_examined":examined*2,
            "both_barriers_touched":both_touch,
            "tick_stop_first":stop_first,"tick_take_first":take_first,
            "not_real_trades":True,
            "entry_at_first_tick_only_not_broker_fill":True}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--ticks",type=Path,required=True)
    p.add_argument("--m1",type=Path,required=True)
    p.add_argument("--start",required=True)
    p.add_argument("--end",required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    start=pd.Timestamp(a.start,tz="UTC")
    end=pd.Timestamp(a.end,tz="UTC")
    if not (pd.Timestamp("2023-01-01",tz="UTC") <= start < end <= pd.Timestamp("2025-05-01",tz="UTC")):
        p.error("Only frozen training dates allowed; no validation/holdout")
    if end-start > pd.Timedelta(days=3):
        p.error("Tick sample must be <=3 days")
    ticks=normalize_ticks(a.ticks,start,end)
    stored=pd.read_parquet(a.m1)
    stored=stored.loc[(stored.index>=start)&(stored.index<end)]
    if stored.index.has_duplicates or stored.empty:
        raise ValueError("Missing matching source candles")
    report={"training_only":True,"real_order_trades":False,
            "tick_csv_sha256":hashlib.sha256(a.ticks.read_bytes()).hexdigest(),
            "m1_parquet_sha256":hashlib.sha256(a.m1.read_bytes()).hexdigest(),
            "start_utc":start.isoformat(),"end_utc_exclusive":end.isoformat(),
            "ticks":len(ticks),
            "comparison":compare_bars(ticks,stored),
            "synthetic_first_touch":ambiguity_audit(ticks,stored)}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("DUKASCOPY_TICK_PARITY_AUDIT",json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
