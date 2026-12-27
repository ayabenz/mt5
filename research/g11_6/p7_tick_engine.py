"""P7 tick Renko: causal, segmented event stream and first-following-tick decisions.

Research-only signal generator. No fills, optimization, or broker parity claims.
One closed M5 decision may be produced per interval; tick direction is known at
the event timestamp, not retroactively at the start of its candle.
"""
from dataclasses import dataclass
import math
import pandas as pd

@dataclass(frozen=True)
class Event:
    timestamp: pd.Timestamp
    side: int
    bid: float
    ask: float
    bricks: int
    segment: int

class TickRenko:
    def __init__(self, brick=2.0, reset_gap_hours=72):
        if not math.isfinite(brick) or brick<=0:
            raise ValueError("positive fixed brick required")
        self.brick=float(brick)
        self.reset_gap=pd.Timedelta(hours=reset_gap_hours)
        self.anchor=None
        self.direction=0
        self.last_ts=None
        self.segment=0

    def update(self, timestamp, bid, ask):
        ts=pd.Timestamp(timestamp)
        if ts.tz is None:
            raise ValueError("timezone-aware UTC timestamps required")
        if not (math.isfinite(bid) and math.isfinite(ask) and 0<bid<=ask):
            raise ValueError("invalid bid/ask quote")
        if self.last_ts is not None and ts<self.last_ts:
            raise ValueError("tick timestamps out of order")
        if self.last_ts is not None and ts-self.last_ts>self.reset_gap:
            self.anchor=None
            self.direction=0
            self.segment+=1
        self.last_ts=ts
        if self.anchor is None:
            self.anchor=float(bid)
            return None
        delta=bid-self.anchor
        side=1 if delta>=self.brick else -1 if delta<=-self.brick else 0
        if side==0:
            return None
        n=int(math.floor(abs(delta)/self.brick+1e-10))
        turning=self.direction!=0 and side!=self.direction
        if turning and n<2:
            return None
        self.anchor+=side*n*self.brick
        self.direction=side
        return Event(ts,side,float(bid),float(ask),n,self.segment) if turning else None

def tick_events(ticks,brick=2.):
    if ticks.empty or not isinstance(ticks.index,pd.DatetimeIndex) or ticks.index.tz is None:
        raise ValueError("non-empty UTC ticks required")
    r=TickRenko(brick)
    result=[]
    for ts,bid,ask in ticks[["bid","ask"]].itertuples(index=True,name=None):
        ev=r.update(ts,float(bid),float(ask))
        if ev is not None:
            result.append(ev)
    return result

def first_m5_open_after_event(event,ticks):
    """Earliest tick >= boundary after a COMPLETED event candle.

    Never use any quotes within the candle containing the signal as a
    hypothetical fill at its opening. This is a timing audit only.
    """
    boundary=event.timestamp.floor("5min")+pd.Timedelta(minutes=5)
    i=ticks.index.searchsorted(boundary,side="left")
    if i>=len(ticks):
        return None
    t=ticks.index[i]
    if t-event.timestamp>pd.Timedelta(hours=72):
        return None
    return {"signal_time":event.timestamp.isoformat(),
            "first_eligible_tick":t.isoformat(),
            "bid":float(ticks.iloc[i].bid),"ask":float(ticks.iloc[i].ask),
            "direction":event.side}

def compare_event_sets(ticks,brick=2.):
    from research.g11_6.japanese_tick_parity import tick_renko
    actual=tick_events(ticks,brick)
    prior=tick_renko(ticks.bid,brick)
    a=[(x.timestamp.isoformat(),x.side) for x in actual]
    b=[(x["time"],x["signal"]) for x in prior]
    # Segment reset can intentionally differ when the sample crosses a 72h gap.
    return {"actual_events":len(a),"prior_events":len(b),
            "exact_ordered_event_match":a==b,
            "first_difference":next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),None),
            "research_only":True,"tick_fill_backtest":False}
