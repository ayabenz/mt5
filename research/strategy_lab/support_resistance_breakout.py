"""Causal XAUUSD M5 breakout research, TRAINING ONLY.
Three frozen hypotheses: direct close-through, retest, momentum-confirmed.
Zones come from confirmed H1 pivots, available only after H1 candle closes.
No use of validation / untouched holdout.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from backtest_v3 import signals, simulate
from support_resistance import build

START=pd.Timestamp("2023-01-01",tz="UTC")
END=pd.Timestamp("2025-05-01",tz="UTC")
VARIANTS={
    "BR-01":"direct close beyond previously known H1 S/R zone",
    "BR-02":"close breakout then rejection retest within 6 following closed M5 candles",
    "BR-03":"close breakout with prior-average volume + candle body + aligned trend"
}

def breakout_signals(m):
    """m has M5 closed-bar decision timestamps and backward-asof closed H1 zones.
    All comparisons are determined by the LAST completed M5 candle.
    """
    if m.decision.isna().any() or m.decision.duplicated().any():
        raise ValueError("Invalid signal decision timeline")
    volume=m.bid_volume+m.ask_volume
    prior_volume=volume.groupby(m.segment).transform(
        lambda x:x.shift(1).rolling(20,min_periods=20).mean())
    candle_range=(m.bid_high-m.bid_low).replace(0,np.nan)
    body=(m.bid_close-m.bid_open).abs()/candle_range
    m5_atr=m.atr14.replace(0,np.nan)
    output={}
    for key in VARIANTS:
        result=m.set_index("decision")[["atr14","segment"]].copy()
        result["signal"]=0
        output[key]=result
    # BUY crosses resistance and SELL crosses support.
    for side,d in (("r",1),("s",-1)):
        zone=m["h"+side+"level"]
        width=.25*m.hatr
        # Previous bar information is never read from a later bar.
        # Require previous close on the non-breakout side of previous zone.
        previous_close=m.bid_close.groupby(m.segment).shift(1)
        previous_zone=zone.groupby(m.segment).shift(1)
        previous_width=width.groupby(m.segment).shift(1)
        current_beyond=(m.bid_close-zone)*d>width
        previous_inside=(previous_close-previous_zone)*d<=previous_width
        cross=current_beyond&previous_inside&zone.notna()&previous_zone.notna()
        # Confirm zones were not materially redrawn between the two candles.
        cross &= (zone-previous_zone).abs()<=.25*m.hatr
        cross &= ((m.bid_close-m.bid_open)*d>0)

        # Store only a prior fully completed breakout's level and width.
        # A retest may occur at most six subsequent complete M5 candles later.
        level_event=zone.where(cross)
        width_event=width.where(cross)
        group=m.segment
        retest_level=(level_event.groupby(group).ffill(limit=6)
                      .groupby(group).shift(1))
        retest_width=(width_event.groupby(group).ffill(limit=6)
                      .groupby(group).shift(1))
        edge=m.bid_low if d==1 else m.bid_high
        retest=(edge-retest_level).abs()<=retest_width
        retest &= (m.bid_close-retest_level)*d>retest_width
        retest &= (m.bid_close-m.bid_open)*d>0

        volume_ok=(volume/prior_volume.replace(0,np.nan))>=1.20
        body_ok=body>=.60
        displacement=((m.bid_close-zone)*d/m5_atr)>=.20
        trend=(m.htrend==d)&(m.ftrend==d)
        momentum=cross&volume_ok&body_ok&displacement&trend

        for key,condition in (
            ("BR-01",cross),("BR-02",retest),("BR-03",momentum)
        ):
            mask=condition.fillna(False).to_numpy()
            current=output[key]["signal"].to_numpy(copy=True)
            current[mask]=np.where(current[mask]==0,d,0)
            output[key]["signal"]=current
    return output

def compact(result):
    return {k:result.get(k) for k in (
        "trades","eligible_signals","profit_factor","win_rate",
        "net_closed_pnl_idr","max_equity_drawdown_estimate",
        "halted_by_total_dd","rejected","risk_events",
        "valid_for_ea_promotion"
    )}

def main():
    paths=[Path("input")/f"{y}.parquet" for y in (2023,2024,2025)]
    market=pd.concat([pd.read_parquet(p) for p in paths]).sort_index()
    market=market.loc[(market.index>=START)&(market.index<END)]
    if len(market)<500000 or market.index.has_duplicates or market.index.tz is None:
        raise ValueError("Incomplete or invalid training market chronology")
    _,m=build(market,return_context=True)
    candidates={"BR-00":signals(market),**breakout_signals(m)}
    report={
        "training_only":True,"validation_evaluated":False,"holdout_evaluated":False,
        "strategy_approved":False,"tick_parity":False,"historical_usd_news":False,
        "risk_per_trade_pct":1.0,"daily_drawdown_limit_pct":3.,
        "max_drawdown_limit_pct":10.,
        "commission_usd_per_lot_side":3.5,"slippage_usd_per_oz":.05,
        "variant_definitions":VARIANTS,
        "source_hashes":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        "results":{}
    }
    output=Path("breakout-training-report.json")
    folds=[("2023","2023-01-01","2024-01-01"),
           ("2024","2024-01-01","2025-01-01"),
           ("2025-JanApr","2025-01-01","2025-05-01")]
    for name,entry in candidates.items():
        r={"m5_signals":int(entry.signal.ne(0).sum())}
        for key,commission,slippage,risk,diag in (
            ("normal",3.5,.05,.01,False),
            ("stress",7.,.10,.01,False),
            ("shadow",3.5,.05,.001,True)):
            r[key]=compact(simulate(market,entry,commission,slippage,risk=risk,
                                   diagnostic_only=diag,daily_dd_limit=.03))
        r["training_folds"]={}
        for fold,start,end in folds:
            lo=pd.Timestamp(start,tz="UTC");hi=pd.Timestamp(end,tz="UTC")
            sample=market.loc[(market.index>=lo)&(market.index<hi)]
            f=entry.loc[(entry.index>=lo)&(entry.index<hi)]
            r["training_folds"][fold]={
                "signals":int(f.signal.ne(0).sum()),
                "normal":compact(simulate(sample,f,3.5,.05,risk=.01,daily_dd_limit=.03)),
                "shadow":compact(simulate(sample,f,3.5,.05,risk=.001,
                    diagnostic_only=True,daily_dd_limit=.03))
            }
        report["results"][name]=r
        output.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print("BREAKOUT_RESULT",name,json.dumps(r),flush=True)
if __name__=="__main__":
    main()
