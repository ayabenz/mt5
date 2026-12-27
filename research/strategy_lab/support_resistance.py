"""Causal S/R training experiment; no validation or holdout."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from backtest_v3 import closed_bars, indicator_bars, signals, simulate

def zones(bars, minutes, prefix):
    rows=[]
    for seg,g in bars.groupby("segment"):
        pivots={"s":[],"r":[]}
        lo=g.bid_low.to_numpy(); hi=g.bid_high.to_numpy()
        atr=g.atr14.to_numpy()
        for i,t in enumerate(g.index):
            if i>=4 and np.isfinite(atr[i]):
                j=i-2
                for side,a,fn in [("s",lo,np.min),("r",hi,np.max)]:
                    if a[j]==fn(a[i-4:i+1]) and np.sum(a[i-4:i+1]==a[j])==1:
                        reaction=(max(hi[j+1:i+1])-a[j]) if side=="s" else (a[j]-min(lo[j+1:i+1]))
                        if reaction>=atr[i]*.5:
                            pivots[side].append((j,a[j],reaction/atr[i]))
            row={"available":t+pd.Timedelta(minutes=minutes),"segment":seg}
            for side in ("s","r"):
                ps=[p for p in pivots[side] if i-p[0]<=120]
                pivots[side]=ps
                candidates=[]
                for j,p,react in ps:
                    near=[x for x in ps if abs(x[1]-p)<=.25*atr[i]]
                    if len(near)>=2 and max(x[0] for x in near)-min(x[0] for x in near)>=5:
                        center=np.median([x[1] for x in near])
                        if (side=="s" and g.bid_close.iloc[i]>=center-.25*atr[i]) or (side=="r" and g.bid_close.iloc[i]<=center+.25*atr[i]):
                            candidates.append((abs(g.bid_close.iloc[i]-center),center,len(near),np.mean([x[2] for x in near])))
                best=min(candidates,default=(np.nan,np.nan,0,0))
                for name,val in zip(("level","touches","reaction"),best[1:]):
                    row[prefix+side+name]=val
            row[prefix+"atr"]=atr[i]
            row[prefix+"trend"]=np.sign(g.ema20.iloc[i]-g.ema50.iloc[i])
            rows.append(row)
    return pd.DataFrame(rows).sort_values("available")

def build(frame, return_context=False):
    m=indicator_bars(closed_bars(frame,"5min",5))
    m["decision"]=m.index+pd.Timedelta(minutes=5)
    for freq,n,p in [("15min",15,"m"),("1h",60,"h"),("4h",240,"f")]:
        z=zones(indicator_bars(closed_bars(frame,freq,n)),n,p)
        m=pd.merge_asof(m.sort_values("decision"),z,left_on="decision",right_on="available",by="segment",direction="backward",tolerance=pd.Timedelta(minutes=n*3)).drop(columns="available")
    result={}
    for side,d in [("s",1),("r",-1)]:
        level=m["h"+side+"level"]; width=.25*m.hatr
        other=m["hrlevel" if d==1 else "hslevel"]
        # Fixed 1.5 ATR stop and 1.5 RR for comparable research.
        room=(other-m.bid_close)*d>=2.25*m.atr14
        room=room|other.isna()
        if d==1:
            bounce=(m.bid_low<=level+width)&(m.bid_low>=level-width)&(m.bid_close>level+width)&(m.bid_close>m.bid_open)
        else:
            bounce=(m.bid_high>=level-width)&(m.bid_high<=level+width)&(m.bid_close<level-width)&(m.bid_close<m.bid_open)
        confluence=(m["f"+side+"level"]-level).abs()<=width+.25*m.fatr
        mtf=confluence&(m.htrend==d)&(m.ftrend==d)
        momentum=m.rsi14.between(52,70) if d==1 else m.rsi14.between(30,48)
        confirm=(m["m"+side+"level"]-level).abs()<=width+.25*m.matr
        score=20*np.minimum(m["h"+side+"touches"]/3,1)+25*np.minimum(m["h"+side+"reaction"]/2,1)+10*confluence+10*confirm+10+10*momentum
        # Breakout uses the prior candle's frozen opposing zone.
        opposite=m["hrlevel" if d==1 else "hslevel"]
        grouped=m.groupby("segment")
        prev=grouped.bid_close.shift(1)
        old=opposite.groupby(m.segment).shift(1)
        w=width.groupby(m.segment).shift(1)
        broke=((m.bid_close-old)*d>w)&((prev-old)*d<=w)
        breakout_level=old.where(broke).groupby(m.segment).ffill(limit=6).groupby(m.segment).shift(1)
        breakout_width=w.where(broke).groupby(m.segment).ffill(limit=6).groupby(m.segment).shift(1)
        edge=m.bid_low if d==1 else m.bid_high
        retest=(edge-breakout_level).abs()<=breakout_width
        retest &= (m.bid_close-breakout_level)*d>breakout_width
        retest &= (m.bid_close-m.bid_open)*d>0
        result[d]=[bounce&room,bounce&room&mtf,bounce&room&momentum,retest,bounce&room&(score>=70)]
    out={}
    for i in range(5):
        a=result[1][i].fillna(False);b=result[-1][i].fillna(False)
        x=m.set_index("decision")[["atr14","segment"]].copy()
        x["signal"]=np.select([a&~b,b&~a],[1,-1],default=0)
        out[f"SR-{i+1:02d}"]=x
    return (out,m) if return_context else out

def main():
    frame=pd.concat([pd.read_parquet(Path("input")/f"{y}.parquet") for y in (2023,2024,2025)]).sort_index()
    frame=frame.loc[(frame.index>=pd.Timestamp("2023-01-01",tz="UTC"))&(frame.index<pd.Timestamp("2025-05-01",tz="UTC"))]
    assert len(frame)>=500000 and frame.index.is_unique
    candidates={"SR-00":signals(frame),**build(frame)}
    report={"training_only":True,"news_filter_unavailable":True,"tick_parity":False,"risk":.01,"variants":{}}
    for name,s in candidates.items():
        report["variants"][name]={"signals":int(s.signal.ne(0).sum()),"base":simulate(frame,s,3.5,.05,risk=.01),"stress":simulate(frame,s,7.,.10,risk=.01),"shadow":simulate(frame,s,3.5,.05,risk=.001,diagnostic_only=True)}
        print(name,report["variants"][name]["base"],flush=True)
        Path("sr-report.json").write_text(json.dumps(report,indent=2,default=str))
if __name__=="__main__":
    main()
