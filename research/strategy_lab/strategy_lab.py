#!/usr/bin/env python3
"""Guarded strategy grammar and closed-candle generation for research only.

Model JSON is untrusted data. All market logic here is reviewed source code.
Never relax the fixed V3 simulator execution and risk limits.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from backtest_v3 import closed_bars, indicator_bars, signals, simulate
from trade_diagnosis import analyze

START=pd.Timestamp("2023-01-01",tz="UTC")
END=pd.Timestamp("2025-05-01",tz="UTC")
CANDIDATE_KEYS={"entry","rsi_floor_buy","rsi_ceiling_buy","rsi_floor_sell",
                "rsi_ceiling_sell","min_body","min_relative_volume","min_trend_atr"}
ENTRIES={"trend_pullback","trend_breakout","trend_retest","channel_breakout_6","channel_breakout_12","trend_impulse","volatility_squeeze_breakout","liquidity_sweep_reversal"}
MAX_EXPERIMENTS=12

def validate(candidate):
    if type(candidate) is dict and candidate.get("entry")=="expression_v1":
        from open_strategy import validate_program
        return validate_program(candidate)
    if type(candidate) is not dict or set(candidate)!=CANDIDATE_KEYS:
        raise ValueError("Unknown candidate fields")
    if candidate["entry"] not in ENTRIES or type(candidate["entry"]) is not str:
        raise ValueError("Unknown strategy entry grammar")
    integers=("rsi_floor_buy","rsi_ceiling_buy","rsi_floor_sell","rsi_ceiling_sell")
    if not all(type(candidate[k]) is int for k in integers):
        raise ValueError("RSI boundaries must be integers")
    if not (50<=candidate["rsi_floor_buy"]<=60
            <candidate["rsi_ceiling_buy"]<=75
            and 25<=candidate["rsi_floor_sell"]<candidate["rsi_ceiling_sell"]<=50):
        raise ValueError("RSI boundaries outside guarded research envelope")
    allowed={"min_body":(0.0,0.4,0.6),
             "min_relative_volume":(0.0,1.0,1.2),
             "min_trend_atr":(0.0,0.1,0.25)}
    if any(type(candidate[k]) not in (int,float) or
           float(candidate[k]) not in values for k,values in allowed.items()):
        raise ValueError("Filter outside bounded vocabulary")
    return {k:candidate[k] for k in sorted(CANDIDATE_KEYS)}

def candidate_id(candidate):
    c=validate(candidate)
    return hashlib.sha256(json.dumps(c,sort_keys=True,separators=(",",":")).encode()).hexdigest()[:20]

def align_higher(m5,higher,duration,prefix):
    higher=higher[["segment","ema20","ema50"]].copy()
    higher["available"]=higher.index+pd.Timedelta(minutes=duration)
    higher=higher.rename(columns={"ema20":prefix+"_ema20","ema50":prefix+"_ema50"})
    return pd.merge_asof(m5.sort_values("decision"),higher.sort_values("available"),
        left_on="decision",right_on="available",by="segment",direction="backward",
        tolerance=pd.Timedelta(hours=4)).drop(columns=["available"],errors="ignore")

def strategy_signals(frame,candidate):
    c=validate(candidate)
    if c["entry"]=="expression_v1":
        from open_strategy import compile_program
        return compile_program(frame,c)
    if frame.index.tz is None or frame.index.has_duplicates:
        raise ValueError("Timezone-aware unique bid/ask M1 required")
    m5=indicator_bars(closed_bars(frame,"5min",5))
    m15=indicator_bars(closed_bars(frame,"15min",15))
    h1=indicator_bars(closed_bars(frame,"1h",60))
    m5["decision"]=m5.index+pd.Timedelta(minutes=5)
    m5=align_higher(m5,m15,15,"m15")
    m5=align_higher(m5,h1,60,"h1")
    bull=(m5.ema20>m5.ema50)&(m5.m15_ema20>m5.m15_ema50)&(m5.h1_ema20>m5.h1_ema50)
    bear=(m5.ema20<m5.ema50)&(m5.m15_ema20<m5.m15_ema50)&(m5.h1_ema20<m5.h1_ema50)
    if c["entry"]=="trend_pullback":
        buy=(m5.bid_low<=m5.ema20)&(m5.bid_close>m5.ema20)
        sell=(m5.bid_high>=m5.ema20)&(m5.bid_close<m5.ema20)
    elif c["entry"] in ("trend_breakout","channel_breakout_6","channel_breakout_12","trend_impulse"):
        lookback={"trend_breakout":3,"channel_breakout_6":6,
                  "channel_breakout_12":12,"trend_impulse":3}[c["entry"]]
        # Prior completed M5 candles only, no lookahead.
        high=m5.groupby("segment").bid_high.transform(
            lambda x:x.shift(1).rolling(lookback,min_periods=lookback).max())
        low=m5.groupby("segment").bid_low.transform(
            lambda x:x.shift(1).rolling(lookback,min_periods=lookback).min())
        buy=m5.bid_close>high
        sell=m5.bid_close<low
        if c["entry"]=="trend_impulse":
            candle_move=(m5.bid_close-m5.bid_open).abs()
            impulse=candle_move.ge(m5.atr14*0.8)
            buy &= impulse
            sell &= impulse
    elif c["entry"]=="volatility_squeeze_breakout":
        # Break a preceding 12-bar channel after PRIOR ATR compression.
        prev_atr=m5.groupby("segment").atr14.shift(1)
        compression=prev_atr.le(m5.groupby("segment").atr14.transform(
            lambda x:x.shift(1).rolling(60,min_periods=60).quantile(.3)))
        upper=m5.groupby("segment").bid_high.transform(
            lambda x:x.shift(1).rolling(12,min_periods=12).max())
        lower=m5.groupby("segment").bid_low.transform(
            lambda x:x.shift(1).rolling(12,min_periods=12).min())
        buy=compression & m5.bid_close.gt(upper)
        sell=compression & m5.bid_close.lt(lower)
    elif c["entry"]=="liquidity_sweep_reversal":
        # Current completed M5 candle sweeps a PRIOR 12-bar extreme and
        # closes back inside that channel, with opposing H1 direction.
        prior_low=m5.groupby("segment").bid_low.transform(
            lambda x:x.shift(1).rolling(12,min_periods=12).min())
        prior_high=m5.groupby("segment").bid_high.transform(
            lambda x:x.shift(1).rolling(12,min_periods=12).max())
        buy=m5.bid_low.lt(prior_low)&m5.bid_close.gt(prior_low)
        sell=m5.bid_high.gt(prior_high)&m5.bid_close.lt(prior_high)
    elif c["entry"]=="trend_retest":
        # Prior completed retest then current completed confirmation candle.
        pclose=m5.groupby("segment").bid_close.shift(1)
        plow=m5.groupby("segment").bid_low.shift(1)
        phigh=m5.groupby("segment").bid_high.shift(1)
        pema=m5.groupby("segment").ema20.shift(1)
        buy=(plow<=pema)&(pclose>pema)&(m5.bid_close>phigh)
        sell=(phigh>=pema)&(pclose<pema)&(m5.bid_close<plow)
    else:
        raise ValueError("Unregistered entry")
    vol=m5.bid_volume+m5.ask_volume
    past_vol=vol.groupby(m5.segment).transform(
        lambda x:x.shift(1).rolling(20,min_periods=20).mean())
    relative=(vol/past_vol.where(past_vol.gt(0))).replace([np.inf,-np.inf],np.nan)
    body=(m5.bid_close-m5.bid_open).abs()/(
        m5.bid_high-m5.bid_low).replace(0,np.nan)
    sep=(m5.ema20-m5.ema50).abs()/m5.atr14.replace(0,np.nan)
    common=body.ge(c["min_body"])&sep.ge(c["min_trend_atr"])
    if c["min_relative_volume"]>0:
        common &= relative.ge(c["min_relative_volume"])
    if c["entry"]=="liquidity_sweep_reversal":
        # Deliberately countertrend on H1, with M15 reversal confirmation.
        bull=(m5.h1_ema20<m5.h1_ema50)&(m5.m15_ema20>m5.m15_ema50)
        bear=(m5.h1_ema20>m5.h1_ema50)&(m5.m15_ema20<m5.m15_ema50)
    buy &= bull&common&(m5.bid_close>m5.bid_open)&m5.rsi14.between(
        c["rsi_floor_buy"],c["rsi_ceiling_buy"])
    sell &= bear&common&(m5.bid_close<m5.bid_open)&m5.rsi14.between(
        c["rsi_floor_sell"],c["rsi_ceiling_sell"])
    m5["signal"]=np.select([buy.fillna(False),sell.fillna(False)],[1,-1],default=0)
    m5["rel_volume"]=relative
    m5["body_strength"]=body
    m5["trend_sep_atr"]=sep
    return m5.set_index("decision")[["signal","atr14","segment",
                                      "rel_volume","body_strength","trend_sep_atr"]]

def training_report(frame,candidate,files):
    c=validate(candidate)
    if frame.empty or frame.index.tz is None or frame.index.has_duplicates:
        raise ValueError("Invalid input chronology")
    if frame.index.min()<START or frame.index.max()>=END or len(frame)<500000:
        raise ValueError("Incomplete or out-of-sample training data")
    if sorted(p.stem for p in files)!=["2023","2024","2025"]:
        raise ValueError("Training shards must be 2023, 2024, 2025 only")
    import hashlib
    entry=strategy_signals(frame,c)
    baseline=signals(frame)
    exit_policy=c.get("exit") if c["entry"]=="expression_v1" else None
    candidate_result=simulate(frame,entry,3.5,.05,include_trades=True,exit_policy=exit_policy)
    diagnosis=analyze(candidate_result)
    candidate_result.pop("trade_ledger",None)
    # Independent shadow examination: same frozen signals and costs, only
    # 0.1% synthetic fractional risk. DD thresholds are OBSERVED, not enforced.
    # Its results must never affect promotion or overwrite the live policy.
    shadow=simulate(frame,entry,3.5,.05,risk=.001,include_trades=True,
                    exit_policy=exit_policy,diagnostic_only=True)
    shadow_diagnosis=analyze(shadow)
    shadow.pop("trade_ledger",None)
    diagnostic={"schema_version":1,"training_only":True,
        "shadow_only":True,"non_executable_fractional_lots":True,
        "risk_per_trade_pct":0.1,"drawdown_limits_enforced":False,
        "same_frozen_signals":True,"same_execution_costs":True,
        "not_for_strategy_promotion":True,
        "observed_start":"2023-01-01","observed_end_exclusive":"2025-05-01",
        "result":{k:shadow.get(k) for k in
            ("trades","eligible_signals","net_closed_pnl_idr",
             "profit_factor","max_equity_drawdown_estimate",
             "halted_by_total_dd","open_position_at_end","rejected",
             "risk_events","diagnostic_only","shadow_fractional_lots",
             "risk_per_trade_pct","drawdown_limits_enforced",
             "evaluated_to_end_of_input","valid_for_ea_promotion")},
        "diagnosis":shadow_diagnosis}

    # Same frozen signals, higher transaction costs; no parameter tuning.
    stressed=simulate(frame,entry,7.0,.10,exit_policy=exit_policy)
    base_result=simulate(frame,baseline,3.5,.05)
    annual={}
    for year,lo,hi in [("2023","2023-01-01","2024-01-01"),
                       ("2024","2024-01-01","2025-01-01"),
                       ("2025","2025-01-01","2025-05-01")]:
        mask=(frame.index>=pd.Timestamp(lo,tz="UTC"))&(frame.index<pd.Timestamp(hi,tz="UTC"))
        de=(entry.index>=pd.Timestamp(lo,tz="UTC"))&(entry.index<pd.Timestamp(hi,tz="UTC"))
        part=frame.loc[mask]
        if part.empty: raise ValueError("Missing calendar year")
        r=simulate(part,entry.loc[de],3.5,.05,exit_policy=exit_policy)
        annual[year]={k:r.get(k) for k in
            ("trades","net_closed_pnl_idr","profit_factor","max_equity_drawdown_estimate",
             "halted_by_total_dd")}
        annual[year]["independent_equity_reset"]=True
    fields=("trades","net_closed_pnl_idr","profit_factor","max_equity_drawdown_estimate",
            "halted_by_total_dd","eligible_signals","rejected","open_position_at_end")
    return {"candidate":c,"candidate_id":candidate_id(c),
            "training_only":True,"validation_evaluated":False,"holdout_evaluated":False,
            "strategy_approved":False,"risk_parameters_modified":False,
            "risk_policy":{"risk_per_trade_pct":2.0,"daily_dd_pct":5.0,"max_total_dd_pct":10.0},
            "technical_only_no_historical_news":True,"no_mt5_tick_parity":True,
            "data_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
            "training_start":"2023-01-01","training_end_exclusive":"2025-05-01",
            "training_m1_bars":len(frame),
            "candidate_m5_signals":int(entry.signal.ne(0).sum()),
            "baseline_m5_signals":int(baseline.signal.ne(0).sum()),
            "diagnosis":diagnosis,
            "low_risk_diagnostic":diagnostic,
            "execution_cost_stress":{"commission_usd_per_lot_side":7.0,
               "slippage_usd_per_oz":0.10,
               "result":{k:stressed.get(k) for k in
                   ("trades","profit_factor","net_closed_pnl_idr",
                    "max_equity_drawdown_estimate","halted_by_total_dd")},
               "same_frozen_signals":True,"training_only":True},
            "baseline":{k:base_result.get(k) for k in fields},
            "candidate_result":{k:candidate_result.get(k) for k in fields},
            "independent_training_years":annual,
            "research_note":"Training-only bar proxy; costs fixed at 3.5 USD/lot/side and 0.05 USD/oz slippage. News/BE/trailing/tick parity not validated."}

def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--candidate",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("shards",nargs="+",type=Path)
    a=parser.parse_args()
    c=validate(json.loads(a.candidate.read_text()))
    files=sorted(a.shards)
    if {p.stem for p in files}!={"2023","2024","2025"}:
        raise ValueError("Wrong year shards")
    frame=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    frame=frame.loc[(frame.index>=START)&(frame.index<END)]
    report=training_report(frame,c,files)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,sort_keys=True,allow_nan=False,indent=2)+"\n")
    print("LAB_TRAINING",report["candidate_id"],report["candidate_result"]["trades"],
          report["candidate_result"]["profit_factor"],report["candidate_result"]["max_equity_drawdown_estimate"])

if __name__=="__main__":
    main()
