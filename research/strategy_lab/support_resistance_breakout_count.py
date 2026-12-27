"""Count completed XAUUSD M5 S/R breakout EVENTS, no trading simulation.

Uses exact BR-01 raw crossover conditions; deduplicates same-side/same-zone
crossings within 6 completed M5 candles. Each breakout event may be confirmed
by at most one retest within the next six closed M5 bars. Momentum is defined
at the breakout candle (volume ratio >=1.2, body >=0.6, displacement >=0.2
M5 ATR, H1/H4 EMA direction aligned). No lookahead for breakout detection;
retest confirmation becomes available only at its later closed candle.
"""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from support_resistance import build
from support_resistance_breakout import START, END

def count_events(m):
    if m.decision.isna().any() or m.decision.duplicated().any():
        raise ValueError("Nonunique or missing decision timestamps")
    volume=m.bid_volume+m.ask_volume
    prior_volume=volume.groupby(m.segment).transform(
        lambda s:s.shift(1).rolling(20,min_periods=20).mean())
    body=(m.bid_close-m.bid_open).abs()/(m.bid_high-m.bid_low).replace(0,np.nan)
    rows=[]
    seg=m.segment.to_numpy()
    time=m.decision.to_numpy()
    close=m.bid_close.to_numpy()
    opened=m.bid_open.to_numpy()
    low=m.bid_low.to_numpy()
    high=m.bid_high.to_numpy()
    volume_ok=(volume/prior_volume.replace(0,np.nan)>=1.2).fillna(False).to_numpy()
    body_ok=(body>=.6).fillna(False).to_numpy()
    m5atr=m.atr14.to_numpy()
    htrend=m.htrend.to_numpy()
    ftrend=m.ftrend.to_numpy()
    for side,d in (("r",1),("s",-1)):
        zone=m["h"+side+"level"]
        width=.25*m.hatr
        oldzone=zone.groupby(m.segment).shift(1)
        oldwidth=width.groupby(m.segment).shift(1)
        prevclose=m.bid_close.groupby(m.segment).shift(1)
        cross=((m.bid_close-zone)*d>width)&(
            (prevclose-oldzone)*d<=oldwidth)&zone.notna()&oldzone.notna()&(
            (zone-oldzone).abs()<=.25*m.hatr)&(
            (m.bid_close-m.bid_open)*d>0)
        indices=np.flatnonzero(cross.fillna(False).to_numpy())
        levels=zone.to_numpy()
        widths=width.to_numpy()
        last_index=None
        last_level=None
        for i in indices:
            z=float(levels[i]);w=float(widths[i])
            # Re-crossing almost the same zone within 6 bars is one episode.
            if (last_index is not None and i-last_index<=6 and
                seg[i]==seg[last_index] and abs(z-last_level)<=w):
                continue
            last_index=i;last_level=z
            momentum=(bool(volume_ok[i]) and bool(body_ok[i]) and
                np.isfinite(m5atr[i]) and m5atr[i]>0 and
                (close[i]-z)*d/m5atr[i]>=.2 and
                htrend[i]==d and ftrend[i]==d)
            retest_index=None
            # ONLY following completed bars may confirm a retest.
            for j in range(i+1,min(len(m),i+7)):
                if seg[j]!=seg[i]:break
                edge=low[j] if d==1 else high[j]
                if (abs(edge-z)<=w and (close[j]-z)*d>w
                    and (close[j]-opened[j])*d>0):
                    retest_index=j
                    break
            rows.append({"breakout_time":pd.Timestamp(time[i]).isoformat(),
                "side":"BUY_above_resistance" if d==1 else "SELL_below_support",
                "zone_level":round(z,5),
                "zone_half_width":round(w,5),
                "momentum_confirmed":momentum,
                "retest_confirmed":retest_index is not None,
                "retest_time":(pd.Timestamp(time[retest_index]).isoformat()
                               if retest_index is not None else None)})
    rows.sort(key=lambda x:(x["breakout_time"],x["side"]))
    return rows

def summarize(events):
    result={}
    for name,items in (("all",events),
        *[(year,[e for e in events if e["breakout_time"].startswith(year)])
          for year in ("2023","2024","2025")]):
        result[name]={
            "breakout_events":len(items),
            "momentum_confirmed":sum(e["momentum_confirmed"] for e in items),
            "retest_confirmed":sum(e["retest_confirmed"] for e in items),
            "both_momentum_and_retest":sum(
                e["momentum_confirmed"] and e["retest_confirmed"] for e in items),
            "buy_breakouts":sum(e["side"]=="BUY_above_resistance" for e in items),
            "sell_breakouts":sum(e["side"]=="SELL_below_support" for e in items),
            "buy_retest_confirmed":sum(
                e["retest_confirmed"] and e["side"]=="BUY_above_resistance" for e in items),
            "sell_retest_confirmed":sum(
                e["retest_confirmed"] and e["side"]=="SELL_below_support" for e in items)
        }
    return {period:{key:int(value) for key,value in counters.items()}
            for period,counters in result.items()}

def json_numpy_scalar(value):
    """Normalize NumPy scalars without silently stringifying unknown objects."""
    if isinstance(value,np.generic):
        return value.item()
    raise TypeError(f"Unsupported report type: {type(value).__name__}")

def main():
    files=[Path("input")/f"{year}.parquet" for year in (2023,2024,2025)]
    market=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    market=market.loc[(market.index>=START)&(market.index<END)]
    if len(market)<500000 or market.index.has_duplicates or market.index.tz is None:
        raise ValueError("Insufficient training-only data")
    _,m=build(market,return_context=True)
    events=count_events(m)
    report={
        "symbol":"XAUUSD","period_start":"2023-01-01",
        "period_end_exclusive":"2025-05-01",
        "timeframe":"M5","zones":"confirmed H1 S/R pivots",
        "definition":"M5 close through outer zone boundary, prior M5 close not beyond prior outer zone; direction candle; stable zone",
        "deduplication":"same direction, same zone within 6 M5 bars => one episode",
        "retest_definition":"one of next 6 closed M5 bars touches zone and closes beyond boundary",
        "momentum_definition":"volume ratio >=1.2, body/range >=0.6, breakout >=0.2 ATR M5, H1/H4 trends aligned",
        "retest_is_future_confirmation":True,
        "no_trade_or_profit_simulation":True,
        "validation_evaluated":False,"holdout_evaluated":False,
        "data_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        "counts":summarize(events),
        "events":events
    }
    Path("breakout-count-report.json").write_text(
        json.dumps(report,indent=2,allow_nan=False,default=json_numpy_scalar)+"\n")
    print("BREAKOUT_COUNTS",json.dumps(report["counts"],sort_keys=True),flush=True)

if __name__=="__main__":
    main()
