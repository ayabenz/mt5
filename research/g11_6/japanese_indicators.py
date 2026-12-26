"""Training-only Japanese chart hypotheses; real bid/ask execution via V3."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from backtest_v3 import closed_bars, indicator_bars, simulate
from strategy_lab import START, END, strategy_signals, candidate_id
from research.g11_6.ablation import SOURCE, BASE_ID, variants

def features(g):
    o,h,l,c=(g["bid_"+k] for k in ("open","high","low","close"))
    def mid(n): return (h.rolling(n).max()+l.rolling(n).min())/2
    t,k=mid(9),mid(26)
    a,b=((t+k)/2).shift(26),mid(52).shift(26)
    top=pd.concat([a,b],axis=1).max(axis=1,skipna=False)
    bot=pd.concat([a,b],axis=1).min(axis=1,skipna=False)
    bull=(c>top)&(t>k)&(c>h.shift(26))
    bear=(c<bot)&(t<k)&(c<l.shift(26))
    hc=(o+h+l+c)/4
    ho=np.empty(len(g)); ho[0]=(o.iloc[0]+c.iloc[0])/2
    for i in range(1,len(g)): ho[i]=(ho[i-1]+hc.iloc[i-1])/2
    ho=pd.Series(ho,index=g.index)
    up,dn=hc>ho,hc<ho
    body=(c-o).abs(); span=h-l
    lower=np.minimum(o,c)-l; upper=h-np.maximum(o,c)
    def sig(x,y): return np.select([x&~y,y&~x],[1,-1],default=0)
    f=pd.DataFrame(index=g.index)
    f["cloud"]=sig(bull,bear)
    f["kumo_break"]=sig(bull&(c.shift()<=top.shift()),bear&(c.shift()>=bot.shift()))
    f["tk_cross"]=sig(bull&(t.shift()<=k.shift()),bear&(t.shift()>=k.shift()))
    f["kijun_pullback"]=sig(bull&(l<=k)&(c>o),bear&(h>=k)&(c<o))
    f["kumo_twist"]=sig(bull&(a>b)&(a.shift()<=b.shift()),bear&(a<b)&(a.shift()>=b.shift()))
    f["ha_flip"]=sig(up&dn.shift(fill_value=False),dn&up.shift(fill_value=False))
    f["ha_confirm"]=sig(up&up.shift(fill_value=False)&~up.shift(2,fill_value=False),dn&dn.shift(fill_value=False)&~dn.shift(2,fill_value=False))
    f["ha_wickless"]=sig(up&(l>=ho)&(hc-ho>=g.atr14*.2),dn&(h<=ho)&(ho-hc>=g.atr14*.2))
    f["engulfing"]=sig((c>o)&(c.shift()<o.shift())&(o<=c.shift())&(c>=o.shift()),(c<o)&(c.shift()>o.shift())&(o>=c.shift())&(c<=o.shift()))
    f["pinbar"]=sig((span>0)&(lower>=2*body)&(upper<=span*.2)&(c>o)&(body>0),(span>0)&(upper>=2*body)&(lower<=span*.2)&(c<o)&(body>0))
    f["star"]=sig((c.shift(2)<o.shift(2))&(body.shift()<=body.shift(2)*.4)&(c>o)&(c>(o.shift(2)+c.shift(2))/2),(c.shift(2)>o.shift(2))&(body.shift()<=body.shift(2)*.4)&(c<o)&(c<(o.shift(2)+c.shift(2))/2))
    strong=(span>0)&(body>=span*.7)
    f["marubozu"]=sig(strong&(c>o),strong&(c<o))
    f["soldiers_crows"]=sig((c>o)&(c.shift()>o.shift())&(c.shift(2)>o.shift(2))&(c>c.shift())&(c.shift()>c.shift(2))&(o.between(o.shift(),c.shift()))&(o.shift().between(o.shift(2),c.shift(2))), (c<o)&(c.shift()<o.shift())&(c.shift(2)<o.shift(2))&(c<c.shift())&(c.shift()<c.shift(2))&(o.between(c.shift(),o.shift()))&(o.shift().between(c.shift(2),o.shift(2))))
    f["inside_break"]=sig((h.shift()<h.shift(2))&(l.shift()>l.shift(2))&(c>h.shift(2)),(h.shift()<h.shift(2))&(l.shift()>l.shift(2))&(c<l.shift(2)))
    f["doji_break"]=sig((body.shift()<=span.shift()*.1)&(c>h.shift()),(body.shift()<=span.shift()*.1)&(c<l.shift()))
    for name,size in [("renko_fixed_1",np.full(len(g),1.)),("renko_fixed_2",np.full(len(g),2.)),("renko_atr",g.atr14.shift().to_numpy())]:
        reversal,continuation=renko(c.to_numpy(),size)
        f[name+"_reversal"]=reversal
        f[name+"_continuation"]=continuation
    return f

def renko(prices,sizes):
    """Close-sampled two-brick reversal; freeze pending size until a brick completes."""
    rev=np.zeros(len(prices),dtype=int); cont=rev.copy()
    anchor=float(prices[0]); direction=run=0; pending=None
    for i in range(1,len(prices)):
        if pending is None:
            if not np.isfinite(sizes[i]) or sizes[i]<=0: continue
            pending=float(sizes[i])
        s=pending; delta=prices[i]-anchor
        d=1 if delta>=s else -1 if delta<=-s else 0
        if not d: continue
        turning=direction!=0 and d!=direction
        n=int(abs(delta)/s)
        if turning and n<2: continue
        anchor+=d*n*s
        prior_run=run
        run=n-1 if turning else run+n if d==direction else n
        if turning: rev[i]=d
        if run>=2 and (turning or direction!=d or prior_run<2): cont[i]=d
        direction=d; pending=None
    return rev,cont

def build(data):
    m=indicator_bars(closed_bars(data,"5min",5))
    f=pd.concat([features(g) for _,g in m.groupby("segment")]).sort_index()
    aligned=m[["segment","atr14"]].join(f)
    aligned["decision"]=aligned.index+pd.Timedelta(minutes=5)
    for tf,n in [("15min",15),("1h",60)]:
        q=indicator_bars(closed_bars(data,tf,n))
        q["trend"]=pd.concat([features(g)["cloud"] for _,g in q.groupby("segment")]).sort_index()
        q["available"]=q.index+pd.Timedelta(minutes=n)
        aligned=pd.merge_asof(aligned.sort_values("decision"),q[["segment","available","trend"]].rename(columns={"trend":f"trend{n}"}).sort_values("available"),left_on="decision",right_on="available",by="segment",direction="backward",tolerance=pd.Timedelta(hours=4)).drop(columns="available")
    aligned=aligned.set_index("decision")
    signals={}
    for name in f.columns:
        if name=="cloud": continue
        s=aligned[name]
        signals[name]=s
        signals[name+"_mtf"]=s.where((s==aligned.trend15)&(s==aligned.trend60),0)
    signals["cloud_ha"]=aligned.ha_confirm.where(aligned.ha_confirm==aligned.cloud,0)
    signals["cloud_candle"]=aligned.engulfing.where(aligned.engulfing==aligned.cloud,0)
    signals["renko_ha"]=aligned.renko_fixed_1_continuation.where(aligned.renko_fixed_1_continuation==aligned.ha_wickless,0)
    return {name:aligned[["atr14","segment"]].assign(signal=s) for name,s in signals.items()}

def self_test():
    r,c=renko(np.array([100,101,102,101,100,99,98]),np.ones(7))
    assert r.tolist()==[0,0,0,0,-1,0,0] and c[2]==1 and c[5]==-1
    ix=pd.date_range("2024-01-01",periods=120,freq="5min",tz="UTC")
    p=pd.Series(100+np.sin(np.arange(120)/4)*3+np.arange(120)*.1,index=ix)
    g=pd.DataFrame(dict(bid_open=p-.2,bid_high=p+.4,bid_low=p-.4,bid_close=p,atr14=1.))
    pd.testing.assert_frame_equal(features(g).iloc[:100],features(g.iloc[:100]))
    assert not features(g).kumo_break.iloc[:77].any()

def main():
    self_test()
    source=json.loads(SOURCE.read_text())
    assert candidate_id(source["candidate"])==BASE_ID
    files=[Path(f"input/{y}.parquet") for y in (2023,2024,2025)]
    digests={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    assert digests==source["data_sha256"]
    data=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    data=data.loc[(data.index>=START)&(data.index<END)]
    assert len(data)>500000 and not data.index.has_duplicates and data.index.tz is not None
    out=Path("japanese-output");out.mkdir(exist_ok=True)
    decisions=build(data)
    decisions={"g11_6_buy_baseline":strategy_signals(data,variants(source["candidate"])["A_buy_only"]),**decisions}
    rows=[]
    for name,decision in decisions.items():
        row={"name":name,"signals":int(decision.signal.ne(0).sum())}
        for mode,commission,slippage,risk,diag in [("primary",3.5,.05,.01,False),("shadow",3.5,.05,.001,True),("stress",7,.10,.01,False)]:
            result=simulate(data,decision,commission,slippage,risk=risk,diagnostic_only=diag,exit_policy={"sl_atr":2.,"reward_risk":2.5})
            row[mode]=result
        rows.append(row)
        (out/"summary.json").write_text(json.dumps({"training_only":True,"validation_evaluated":False,"holdout_evaluated":False,"approved":False,"news_mode":"technical_only_no_news","data_sha256":digests,"results":rows},indent=2,allow_nan=False))
        pd.json_normalize(rows).drop(columns=[c for c in pd.json_normalize(rows).columns if c.endswith("risk_events")],errors="ignore").to_csv(out/"comparison.csv",index=False)
        print(name, row["primary"]["trades"],row["primary"]["profit_factor"],row["shadow"]["profit_factor"],flush=True)

if __name__=="__main__": main()
