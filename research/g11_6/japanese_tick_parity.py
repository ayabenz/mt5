"""Causal tick Renko audit. Tick-price signals only, no synthetic fills.
Input is Dukascopy CSV with timestamp,bid,ask; test on training days only.
"""
import argparse,csv,json
from pathlib import Path
import pandas as pd

def load_ticks(path):
    raw=pd.read_csv(path)
    if not {"timestamp","bidPrice","askPrice"}.issubset(raw):
        raise ValueError("Required Dukascopy timestamp,bidPrice,askPrice columns absent")
    ts=pd.to_datetime(raw.timestamp,utc=True,unit="ms")
    if ts.isna().any() or not ts.is_monotonic_increasing:
        raise ValueError("Unsorted or invalid tick chronology")
    if (raw.askPrice<raw.bidPrice).any() or (raw.bidPrice<=0).any():
        raise ValueError("Invalid bid/ask quotes")
    return pd.DataFrame({"bid":raw.bidPrice.astype(float).to_numpy(),
       "ask":raw.askPrice.astype(float).to_numpy()},index=ts)

def tick_renko(prices,brick):
    """No future reconstruction, fixed-brick 2-brick reversal.
    Every emitted event is timestamped at the tick when known.
    """
    if not 0<brick<10000:raise ValueError("Invalid brick")
    anchor=None;direction=0;result=[]
    for ts,price in prices.items():
        if anchor is None:anchor=float(price);continue
        delta=float(price)-anchor
        side=1 if delta>=brick else -1 if delta<=-brick else 0
        if side==0:continue
        count=int(abs(delta)//brick)
        turning=direction!=0 and side!=direction
        if turning and count<2:continue
        anchor+=side*count*brick
        if turning:result.append({"time":ts.isoformat(),"signal":side,"bid_at_signal":float(price),"brick_count":count})
        direction=side
    return result

def compare(ticks,brick=2.):
    exact=tick_renko(ticks.bid,brick)
    # M5-close approximation uses only observed M5 closes, never high/low to synthesize path.
    closes=ticks.bid.resample("5min",label="right",closed="left").last().dropna()
    proxy=tick_renko(closes,brick)
    exact_by_bar={}
    for x in exact:
        label=pd.Timestamp(x["time"]).floor("5min")+pd.Timedelta(minutes=5)
        exact_by_bar.setdefault(label,[]).append(x["signal"])
    proxy_by_bar={}
    for x in proxy:
        label=pd.Timestamp(x["time"])
        proxy_by_bar.setdefault(label,[]).append(x["signal"])
    keys=set(exact_by_bar)|set(proxy_by_bar)
    matches=sum(exact_by_bar.get(k,[])==proxy_by_bar.get(k,[]) for k in keys)
    return {"tick_events":len(exact),"m5_proxy_events":len(proxy),
        "event_bar_union":len(keys),"matching_event_bars":matches,
        "disagreement_bars":len(keys)-matches,
        "parity_confirmed":len(keys)>0 and matches==len(keys),
        "sample_only":True,"price_source":"Dukascopy_bid","orders_sent":0,
        "first_tick_events":exact[:20]}

def main():
    p=argparse.ArgumentParser();p.add_argument("--ticks",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--brick",type=float,default=2.);a=p.parse_args()
    data=load_ticks(a.ticks)
    if data.index.min().year!=2024 or data.index.max().year!=2024:
        raise ValueError("P3 diagnostic accepts 2024 training data only")
    result=compare(data,a.brick);result["ticks"]=len(data)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+"\n")
    print("RENKO_TICK_PARITY",json.dumps({k:v for k,v in result.items() if k!="first_tick_events"}))
if __name__=="__main__":main()
