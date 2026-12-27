"""Pre-registered SR-06..SR-13 training hypotheses, not validated for live trading.
Causality: zone data uses confirmed pivots and higher-timeframe candle closes.
The research run must access training shards ONLY.
"""
import json
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from backtest_v3 import signals, simulate
from support_resistance import build

START=pd.Timestamp("2023-01-01",tz="UTC")
END=pd.Timestamp("2025-05-01",tz="UTC")
NAMES={
    "SR-05":"original quality-score control",
    "SR-06":"S/R-boundary stop and fixed 1.5R target",
    "SR-07":"S/R-boundary stop and opposing-zone target",
    "SR-08":"volatility-aware quality-score threshold",
    "SR-09":"reject heavily retested zones",
    "SR-10":"confirmed wick rejection candle",
    "SR-11":"trend-regime filter",
    "SR-12":"liquidity sweep and reclaim",
    "SR-13":"pre-registered combined rejection/regime/sweep"
}
def make_signals(m):
    """Return immutable-signal snapshots; SL/TP prices are entry-time inputs."""
    out={}
    for name in NAMES:
        out[name]=m.set_index("decision")[["atr14","segment"]].copy()
        out[name]["signal"]=0
        if name in ("SR-06","SR-07"):
            out[name]["sr_sl_price"]=np.nan
            if name=="SR-07":
                out[name]["sr_tp_price"]=np.nan

    for side,d in (("s",1),("r",-1)):
        level=m["h"+side+"level"]
        width=.25*m.hatr
        h_opposite=m["hrlevel" if d==1 else "hslevel"]
        opposite=h_opposite.combine_first(m["mrlevel" if d==1 else "mslevel"])
        close=m.bid_close
        low=m.bid_low
        high=m.bid_high
        body=(close-m.bid_open).abs()
        bottom=m.bid_low if d==1 else m.bid_high
        bounce=((bottom-level).abs()<=width)&((close-level)*d>width)&((close-m.bid_open)*d>0)
        room=((h_opposite-close)*d>=2.25*m.atr14)|h_opposite.isna()
        confluence=(m["f"+side+"level"]-level).abs()<=width+.25*m.fatr
        confirm=(m["m"+side+"level"]-level).abs()<=width+.25*m.matr
        momentum=m.rsi14.between(52,70) if d==1 else m.rsi14.between(30,48)
        score=(20*np.minimum(m["h"+side+"touches"]/3,1)
             +25*np.minimum(m["h"+side+"reaction"]/2,1)
             +10*confluence+10*confirm+10+10*momentum)
        quality=bounce&room&(score>=70)
        stop=level-d*(width+.1*m.atr14)
        # Fixed stop proxy based on the signal-bar close; final per-trade risk
        # and R:R use the actual bid/ask OPEN in simulate().
        stop_distance=(close-stop)*d
        stop_valid=stop_distance.between(.25*m.atr14,3.5*m.atr14)
        target=opposite-d*.15*m.atr14
        target_distance=(target-close)*d
        profit_room=(target_distance>=1.5*(stop_distance+.5))&(target_distance<=12*m.atr14)

        atr_reference=m.hatr.groupby(m.segment).transform(
            lambda s:s.shift(1).rolling(120,min_periods=40).median())
        relative_atr=m.hatr/atr_reference.replace(0,np.nan)
        adaptive_threshold=np.where(relative_atr>=1.25,80,65)
        recent_touches=m["h"+side+"touches"].between(2,3)
        wick=((m.bid_open-m.bid_low).clip(lower=0) if d==1
              else (m.bid_high-m.bid_open).clip(lower=0))
        candle_range=(high-low).replace(0,np.nan)
        # Directional wick and confirmed close, not merely bullish/bearish body.
        pin=(wick>=body*1.5)&(wick/candle_range>=.45)&((close-m.bid_open)*d>0)
        trend=(m.htrend==d)&(m.ftrend==d)&(
            ((m.ema20-m.ema50)*d)>=.15*m.atr14)
        # Intrabar sweep is observed only after the M5 candle has CLOSED.
        sweep=((bottom-level)*d< -width)&((close-level)*d>width)&(
            (close-m.bid_open)*d>0)&m["h"+side+"touches"].ge(2)

        choices={
            "SR-05":quality,
            "SR-06":quality&stop_valid,
            "SR-07":quality&stop_valid&profit_room&opposite.notna(),
            "SR-08":bounce&room&(score>=adaptive_threshold)&relative_atr.notna(),
            "SR-09":quality&recent_touches,
            "SR-10":quality&pin,
            "SR-11":quality&trend,
            "SR-12":sweep&room,
            "SR-13":(quality&recent_touches&trend&pin)|(sweep&trend&momentum)
        }
        for name,condition in choices.items():
            sel=condition.fillna(False).to_numpy()
            arr=out[name]["signal"].to_numpy(copy=True)
            arr[sel]=np.where(arr[sel]==0,d,0)  # resolve both-side conflict conservatively
            out[name]["signal"]=arr
            if name in ("SR-06","SR-07"):
                out[name].loc[sel,"sr_sl_price"]=stop.to_numpy()[sel]
                if name=="SR-07":
                    out[name].loc[sel,"sr_tp_price"]=target.to_numpy()[sel]
    return out

def main():
    files=[Path("input")/f"{year}.parquet" for year in (2023,2024,2025)]
    frame=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    frame=frame.loc[(frame.index>=START)&(frame.index<END)]
    assert len(frame)>=500000 and frame.index.is_unique and frame.index.tz is not None
    _,m=build(frame,return_context=True)
    candidates={"SR-00":signals(frame),**make_signals(m)}
    report={"training_only":True,"validation_evaluated":False,"holdout_evaluated":False,
        "news_filter_unavailable":True,"tick_parity":False,
        "risk_per_trade_pct":1.0,"daily_drawdown_limit_pct":3.,
        "max_total_dd_pct":10., "slippage_usd_per_oz":.05,
        "commission_usd_per_lot_side":3.5,"definitions":NAMES,
        "data_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        "variants":{}}
    target=Path("sr-v2-report.json")
    for name,entry in candidates.items():
        metrics={}
        for label,commission,slippage,risk,diagnostic in (
            ("base",3.5,.05,.01,False),("stress",7.,.10,.01,False),
            ("shadow",3.5,.05,.001,True)):
            raw=simulate(frame,entry,commission,slippage,risk=risk,
                diagnostic_only=diagnostic,daily_dd_limit=.03)
            metrics[label]={k:raw.get(k) for k in ("trades","eligible_signals",
                "net_closed_pnl_idr","profit_factor","win_rate",
                "max_equity_drawdown_estimate","halted_by_total_dd",
                "rejected","risk_events","shadow_fractional_lots",
                "valid_for_ea_promotion")}
        report["variants"][name]={"signals":int(entry.signal.ne(0).sum()),**metrics}
        target.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print("SR_RESULT",name,json.dumps({"base":metrics["base"],"stress":metrics["stress"]}),flush=True)
if __name__=="__main__":
    main()
