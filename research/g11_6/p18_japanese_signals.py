"""P18: closed-M5 Japanese indicator event generator from actual ticks.

Generate events only after completed 5-minute bars; execute on a later tick.
These are fixed research hypotheses, NOT an optimization or approved EA.
"""
import numpy as np
import pandas as pd
from research.g11_6.p7_tick_engine import tick_events

FROZEN_STRATEGIES=("renko_tick","ichimoku_tk","heikin_ashi_flip","candlestick_engulfing")
def closed_m5(ticks):
    if not ticks.index.is_monotonic_increasing or ticks.index.tz is None:
        raise ValueError("sorted timezone-aware ticks required")
    m=ticks.bid.resample("1min",label="left",closed="left").agg(["first","max","min","last","count"])
    m=m.loc[m["count"].gt(0)]
    bars=m.resample("5min",label="left",closed="left").agg({
        "first":"first","max":"max","min":"min","last":"last","count":"count"})
    minutes=m["count"].resample("5min",label="left",closed="left").count()
    bars=bars.loc[minutes.eq(5)].dropna()
    bars.columns=["open","high","low","close","ticks"]
    return bars

def signals_by_strategy(ticks,kind,brick=2.):
    if kind not in FROZEN_STRATEGIES:
        raise ValueError("unknown frozen Japanese strategy")
    if kind=="renko_tick":
        return [{"timestamp":e.timestamp,"side":e.side} for e in tick_events(ticks,brick)]
    bars=closed_m5(ticks)
    if len(bars)==0:return []
    h,l,c,o=(bars[x] for x in ("high","low","close","open"))
    signal=pd.Series(0,index=bars.index,dtype=int)
    if kind=="ichimoku_tk":
        tenkan=(h.rolling(9).max()+l.rolling(9).min())/2
        kijun=(h.rolling(26).max()+l.rolling(26).min())/2
        span_a=((tenkan+kijun)/2).shift(26)
        span_b=((h.rolling(52).max()+l.rolling(52).min())/2).shift(26)
        cloud_top=pd.concat([span_a,span_b],axis=1).max(axis=1,skipna=False)
        cloud_bot=pd.concat([span_a,span_b],axis=1).min(axis=1,skipna=False)
        buy=(tenkan>kijun)&(tenkan.shift()<=kijun.shift())&(c>cloud_top)&(c>h.shift(26))
        sell=(tenkan<kijun)&(tenkan.shift()>=kijun.shift())&(c<cloud_bot)&(c<l.shift(26))
        signal=np.select([buy,sell],[1,-1],default=0)
    elif kind=="heikin_ashi_flip":
        ha_close=(o+h+l+c)/4
        ha_open=np.empty(len(bars))
        ha_open[0]=(o.iloc[0]+c.iloc[0])/2
        for i in range(1,len(bars)):
            ha_open[i]=(ha_open[i-1]+ha_close.iloc[i-1])/2
        up=ha_close>ha_open;down=ha_close<ha_open
        buy=up&down.shift(fill_value=False)
        sell=down&up.shift(fill_value=False)
        signal=np.select([buy,sell],[1,-1],default=0)
    else:
        buy=(c>o)&(c.shift()<o.shift())&(o<=c.shift())&(c>=o.shift())
        sell=(c<o)&(c.shift()>o.shift())&(o>=c.shift())&(c<=o.shift())
        signal=np.select([buy,sell],[1,-1],default=0)
    return [{"timestamp":t+pd.Timedelta(minutes=5),"side":int(side)}
            for t,side in zip(bars.index,signal) if side!=0]

def signal_integrity(ticks,kind):
    events=signals_by_strategy(ticks,kind)
    seen=[pd.Timestamp(x["timestamp"]) for x in events]
    if seen!=sorted(seen) or any(s.tz is None for s in seen):
        raise ValueError("causality / chronology failure")
    return {"strategy":kind,"signals":len(events),
            "training_only":True,"causal_timestamp_checks_pass":True,
            "independent_validation":False,"approved":False}
