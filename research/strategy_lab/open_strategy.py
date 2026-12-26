"""Sandboxed, declarative AI-designed signal programs (no exec/eval or Python imports).

Indicator and boolean AST are data, not source code. Every lookback is historical.
The M5 signal is decided only after its candle closes; M15/H1 features are
joined after THEIR closed-candle timestamps. Risk execution belongs to V3.
"""
import json
import math
import re

import numpy as np
import pandas as pd

KINDS={"ema","sma","rsi","roc","zscore","bollinger_upper",
       "bollinger_lower","donchian_high","donchian_low",
       "volume_sma","volume_ratio","atr","formula",
       "fvg_bull_retest","fvg_bear_retest","sweep_bull_reversal",
       "sweep_bear_reversal","structure_break_up","structure_break_down",
       "choppiness","efficiency_ratio"}
FRAMES={"M5":("5min",5),"M15":("15min",15),"H1":("1h",60)}
PRICE_SOURCES={"open","high","low","close","volume"}
OPERATORS={"gt","lt","gte","lte","cross_up","cross_down","and","or","not"}
CANDIDATE_KEYS={"entry","indicators","buy_rule","sell_rule","exit"}
MAX_RULE_DEPTH=6
MAX_NODES=48
MAX_INDICATORS=10
ALLOWED_EXIT_SL=(0.75,1.0,1.5,2.0,2.5,3.0)
ALLOWED_EXIT_RR=(1.0,1.25,1.5,2.0,2.5,3.0)

def _finite(x):
    return type(x) in (int,float) and math.isfinite(x)

def _strict_keys(obj,keys):
    return type(obj) is dict and set(obj)==set(keys)

def validate_formula(node,known,depth=0,state=None):
    """Typed numeric AST for user-invented indicators; no eval/exec."""
    if state is None:state={"nodes":0}
    state["nodes"]+=1
    if state["nodes"]>36 or depth>5 or type(node) is not dict:
        raise ValueError("Formula exceeds bounded complexity")
    if len(node)==1:
        if "ref" in node and type(node["ref"]) is str and node["ref"] in known:
            return {"ref":node["ref"]}
        if "value" in node and _finite(node["value"]) and abs(node["value"])<=100000:
            return {"value":float(node["value"])}
    op=node.get("op")
    if op in ("add","sub","mul","div") and _strict_keys(node,{"op","left","right"}):
        return {"op":op,"left":validate_formula(node["left"],known,depth+1,state),
                "right":validate_formula(node["right"],known,depth+1,state)}
    if op=="lag" and _strict_keys(node,{"op","arg","bars"}):
        if type(node["bars"]) is not int or not 1<=node["bars"]<=60:
            raise ValueError("Formula lag must be strictly historical")
        return {"op":op,"bars":node["bars"],
                "arg":validate_formula(node["arg"],known,depth+1,state)}
    if op in ("rolling_mean","rolling_std","rolling_min","rolling_max") and _strict_keys(node,{"op","arg","window"}):
        if type(node["window"]) is not int or not 2<=node["window"]<=240:
            raise ValueError("Invalid formula window")
        return {"op":op,"window":node["window"],
                "arg":validate_formula(node["arg"],known,depth+1,state)}
    raise ValueError("Unsupported formula operation")

def calculate_formula(node,frame,prior):
    values={"open":frame.bid_open.astype(float),"high":frame.bid_high.astype(float),
            "low":frame.bid_low.astype(float),"close":frame.bid_close.astype(float),
            "volume":frame.bid_volume.astype(float),**prior}
    groups=frame["segment"]
    def calc(e):
        if "ref" in e:return values[e["ref"]]
        if "value" in e:return pd.Series(e["value"],index=frame.index)
        op=e["op"]
        a=calc(e["arg"]) if "arg" in e else None
        if op=="lag":return a.groupby(groups).shift(e["bars"])
        if op.startswith("rolling_"):
            w=e["window"]; grouped=a.groupby(groups)
            if op=="rolling_mean":return grouped.transform(lambda s:s.rolling(w,min_periods=w).mean())
            if op=="rolling_std":return grouped.transform(lambda s:s.rolling(w,min_periods=w).std(ddof=0))
            if op=="rolling_min":return grouped.transform(lambda s:s.rolling(w,min_periods=w).min())
            return grouped.transform(lambda s:s.rolling(w,min_periods=w).max())
        a,b=calc(e["left"]),calc(e["right"])
        if op=="add":return a+b
        if op=="sub":return a-b
        if op=="mul":return a*b
        return a/b.replace(0,np.nan)
    out=calc(node).replace([np.inf,-np.inf],np.nan)
    return out

def validate_program(candidate):
    if not _strict_keys(candidate,CANDIDATE_KEYS) or candidate["entry"]!="expression_v1":
        raise ValueError("Expression candidate must have the exact schema")
    indicators=candidate["indicators"]
    if type(indicators) is not list or not 1<=len(indicators)<=MAX_INDICATORS:
        raise ValueError("Indicator count outside safe range")
    known=set(PRICE_SOURCES)|{"atr14"}
    checked=[]
    for spec in indicators:
        is_formula=type(spec) is dict and spec.get("kind")=="formula"
        fields={"id","kind","frame","period","source"} | ({"formula"} if is_formula else set())
        if not _strict_keys(spec,fields):
            raise ValueError("Unexpected indicator fields")
        i,k,tf,period,source=(spec[x] for x in ("id","kind","frame","period","source"))
        if (type(i) is not str or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,30}",i)
            or i in known or k not in KINDS or tf not in FRAMES
            or type(period) is not int or not 2<=period<=240 or source not in PRICE_SOURCES):
            raise ValueError("Invalid indicator specification")
        extra={}
        if is_formula:
            # Only previously declared indicators in the SAME timeframe may be
            # referenced. Cycles, future indexing and arbitrary Python are impossible.
            local=set(PRICE_SOURCES)|{x["id"] for x in checked if x["frame"]==tf}
            extra["formula"]=validate_formula(spec["formula"],local)
        known.add(i)
        checked.append({"id":i,"kind":k,"frame":tf,"period":period,"source":source,**extra})
    state={"nodes":0}
    def check_expression(node,depth):
        state["nodes"]+=1
        if state["nodes"]>MAX_NODES or depth>MAX_RULE_DEPTH or type(node) is not dict:
            raise ValueError("Invalid expression size")
        op=node.get("op")
        if op in ("and","or"):
            if not _strict_keys(node,{"op","args"}) or type(node["args"]) is not list or not 2<=len(node["args"])<=6:
                raise ValueError("Bad boolean group")
            return {"op":op,"args":[check_expression(x,depth+1) for x in node["args"]]}
        if op=="not":
            if not _strict_keys(node,{"op","arg"}):raise ValueError("Bad boolean negation")
            return {"op":op,"arg":check_expression(node["arg"],depth+1)}
        if op not in {"gt","lt","gte","lte","cross_up","cross_down"} or not _strict_keys(node,{"op","left","right"}):
            raise ValueError("Unknown operator or fields")
        def term(t):
            if type(t) is not dict or len(t)!=1:raise ValueError("Expression term must be a ref or constant")
            if "ref" in t and type(t["ref"]) is str and t["ref"] in known:
                return {"ref":t["ref"]}
            if "value" in t and _finite(t["value"]) and -100000<=t["value"]<=100000:
                return {"value":float(t["value"])}
            raise ValueError("Unsafe term")
        left,right=term(node["left"]),term(node["right"])
        if "value" in left and "value" in right:
            raise ValueError("Constant-only expression")
        return {"op":op,"left":left,"right":right}
    buy=check_expression(candidate["buy_rule"],0)
    sell=check_expression(candidate["sell_rule"],0)
    ex=candidate["exit"]
    if (not _strict_keys(ex,{"sl_atr","reward_risk"}) or
        not _finite(ex["sl_atr"]) or float(ex["sl_atr"]) not in ALLOWED_EXIT_SL or
        not _finite(ex["reward_risk"]) or float(ex["reward_risk"]) not in ALLOWED_EXIT_RR):
        raise ValueError("Exit outside bounded risk envelope")
    return {"entry":"expression_v1","indicators":checked,
            "buy_rule":buy,"sell_rule":sell,
            "exit":{"sl_atr":float(ex["sl_atr"]),"reward_risk":float(ex["reward_risk"])}}

def _series(frame,spec,prior=None):
    kind,period=spec["kind"],spec["period"]
    if kind=="formula":
        return calculate_formula(spec["formula"],frame,prior or {})
    source=spec["source"]
    col={"open":"bid_open","high":"bid_high","low":"bid_low",
         "close":"bid_close","volume":"bid_volume"}[source]
    x=frame[col].astype(float)
    def per_segment(fn):
        return frame.groupby("segment",sort=False)[col].transform(fn)
    if kind=="ema":
        return per_segment(lambda s:s.ewm(span=period,adjust=False,min_periods=period).mean())
    if kind=="sma" or kind=="volume_sma":
        if kind=="volume_sma":col="bid_volume"
        return frame.groupby("segment",sort=False)[col].transform(
            lambda s:s.rolling(period,min_periods=period).mean())
    if kind=="rsi":
        def calc(s):
            d=s.diff(); up=d.clip(lower=0).ewm(alpha=1/period,adjust=False,min_periods=period).mean()
            down=(-d.clip(upper=0)).ewm(alpha=1/period,adjust=False,min_periods=period).mean()
            return 100-100/(1+up/down.replace(0,np.nan))
        return per_segment(calc)
    if kind=="roc":
        return per_segment(lambda s:(s/s.shift(period)-1)*100)
    if kind=="zscore":
        return per_segment(lambda s:(s-s.rolling(period,min_periods=period).mean())/
            s.rolling(period,min_periods=period).std().replace(0,np.nan))
    if kind.startswith("bollinger_"):
        def calc(s):
            mean=s.rolling(period,min_periods=period).mean()
            dev=s.rolling(period,min_periods=period).std(ddof=0)
            return mean+(2*dev if kind.endswith("upper") else -2*dev)
        return per_segment(calc)
    if kind.startswith("donchian_"):
        col="bid_high" if kind.endswith("high") else "bid_low"
        # ONLY prior fully closed candles; excludes current candle.
        return frame.groupby("segment",sort=False)[col].transform(
            lambda s:(s.shift(1).rolling(period,min_periods=period).max()
                      if kind.endswith("high") else
                      s.shift(1).rolling(period,min_periods=period).min()))
    if kind=="volume_ratio":
        vol=frame["bid_volume"].astype(float)
        avg=frame.groupby("segment",sort=False)["bid_volume"].transform(
            lambda s:s.shift(1).rolling(period,min_periods=period).mean())
        return vol/avg.replace(0,np.nan)
    if kind in ("fvg_bull_retest","fvg_bear_retest"):
        # Three-bar fair-value gap confirmed at candle t. Entry retest may
        # only use a gap that existed by the PRIOR closed candle (t-1).
        # Minimum gap is 0.05 * ATR14 to exclude near-zero microgaps.
        g=frame.groupby("segment",sort=False)
        prior_high=g.bid_high.shift(2)
        prior_low=g.bid_low.shift(2)
        bullish=(frame.bid_low>prior_high+frame.atr14*0.05)
        bearish=(frame.bid_high<prior_low-frame.atr14*0.05)
        if kind=="fvg_bull_retest":
            lower=prior_high.where(bullish).groupby(frame.segment).ffill(limit=period)
            upper=frame.bid_low.where(bullish).groupby(frame.segment).ffill(limit=period)
            lower=lower.groupby(frame.segment).shift(1)
            upper=upper.groupby(frame.segment).shift(1)
            value=(frame.bid_low<=upper)&(frame.bid_close>lower)&(frame.bid_close>frame.bid_open)
        else:
            upper=prior_low.where(bearish).groupby(frame.segment).ffill(limit=period)
            lower=frame.bid_high.where(bearish).groupby(frame.segment).ffill(limit=period)
            upper=upper.groupby(frame.segment).shift(1)
            lower=lower.groupby(frame.segment).shift(1)
            value=(frame.bid_high>=lower)&(frame.bid_close<upper)&(frame.bid_close<frame.bid_open)
        return value.fillna(False).astype(float)
    if kind in ("sweep_bull_reversal","sweep_bear_reversal",
                "structure_break_up","structure_break_down"):
        g=frame.groupby("segment",sort=False)
        prev_high=g.bid_high.transform(
            lambda q:q.shift(1).rolling(period,min_periods=period).max())
        prev_low=g.bid_low.transform(
            lambda q:q.shift(1).rolling(period,min_periods=period).min())
        if kind=="sweep_bull_reversal":
            condition=(frame.bid_low<prev_low)&(frame.bid_close>prev_low)
        elif kind=="sweep_bear_reversal":
            condition=(frame.bid_high>prev_high)&(frame.bid_close<prev_high)
        elif kind=="structure_break_up":
            condition=frame.bid_close>prev_high
        else:
            condition=frame.bid_close<prev_low
        return condition.fillna(False).astype(float)
    if kind in ("choppiness","efficiency_ratio"):
        g=frame.groupby("segment",sort=False)
        if kind=="efficiency_ratio":
            move=(frame.bid_close-g.bid_close.shift(period)).abs()
            path=g.bid_close.diff().abs().groupby(frame.segment).transform(
                lambda q:q.rolling(period,min_periods=period).sum())
            return (move/path.replace(0,np.nan)).clip(lower=0,upper=1)
        previous=g.bid_close.shift(1)
        tr=pd.concat([frame.bid_high-frame.bid_low,
            (frame.bid_high-previous).abs(),
            (frame.bid_low-previous).abs()],axis=1).max(axis=1)
        total=tr.groupby(frame.segment).transform(
            lambda q:q.rolling(period,min_periods=period).sum())
        maximum=g.bid_high.transform(
            lambda q:q.rolling(period,min_periods=period).max())
        minimum=g.bid_low.transform(
            lambda q:q.rolling(period,min_periods=period).min())
        ratio=total/(maximum-minimum).replace(0,np.nan)
        return (100*np.log10(ratio.where(ratio>0))/np.log10(period)).clip(lower=0,upper=100)
    if kind=="atr":
        # groupby.apply(Series) can become a 2-D frame when there is one
        # segment. Use a fixed-length, index-aligned vector instead.
        previous=frame.groupby("segment",sort=False).bid_close.shift(1)
        tr=pd.concat([frame.bid_high-frame.bid_low,
            (frame.bid_high-previous).abs(),(frame.bid_low-previous).abs()],
            axis=1).max(axis=1)
        return tr.groupby(frame["segment"],sort=False).transform(
            lambda x:x.ewm(alpha=1/period,adjust=False,
                            min_periods=period).mean())
    raise ValueError("Indicator kind unsupported")

def compile_program(frame,candidate):
    """Use actual complete M1 bars and the same timeframe construction as V3."""
    from backtest_v3 import closed_bars,indicator_bars
    from strategy_lab import align_higher
    p=validate_program(candidate)
    frames={}
    for tf,(freq,duration) in FRAMES.items():
        frames[tf]=indicator_bars(closed_bars(frame,freq,duration))
    m5=frames["M5"].copy()
    m5["decision"]=m5.index+pd.Timedelta(minutes=5)
    values={"open":m5.bid_open,"high":m5.bid_high,"low":m5.bid_low,
            "close":m5.bid_close,"volume":m5.bid_volume,
            "atr14":m5.atr14}
    aligned=m5.copy()
    for tf in ("M15","H1"):
        configured=[s for s in p["indicators"] if s["frame"]==tf]
        if not configured:continue
        higher=frames[tf].copy()
        duration=FRAMES[tf][1]
        by_id={}
        for spec in configured:
            by_id[spec["id"]]=_series(higher,spec,by_id)
            higher[spec["id"]]=by_id[spec["id"]]
        higher=higher[["segment"]+[s["id"] for s in configured]]
        higher["available"]=higher.index+pd.Timedelta(minutes=duration)
        aligned=pd.merge_asof(aligned.sort_values("decision"),higher.sort_values("available"),
            left_on="decision",right_on="available",by="segment",direction="backward",
            tolerance=pd.Timedelta(hours=4)).drop(columns=["available","segment_y"],errors="ignore")
        if "segment_x" in aligned:aligned=aligned.rename(columns={"segment_x":"segment"})
        for spec in configured:
            values[spec["id"]]=aligned[spec["id"]]
    m5_values={}
    for spec in p["indicators"]:
        if spec["frame"]=="M5":
            m5_values[spec["id"]]=_series(m5,spec,m5_values)
            values[spec["id"]]=m5_values[spec["id"]]
    # Merge_asof changes the index, so force every feature to positional vectors.
    items={name:pd.Series(np.asarray(v,dtype=float),index=aligned.index)
           for name,v in values.items()}
    def resolve(t):
        if "ref" in t:return items[t["ref"]]
        return pd.Series(float(t["value"]),index=aligned.index)
    def evaluate(node):
        op=node["op"]
        if op in ("and","or"):
            seq=[evaluate(x) for x in node["args"]]
            result=seq[0]
            for x in seq[1:]:
                result=result&x if op=="and" else result|x
            return result
        if op=="not":return ~evaluate(node["arg"])
        a,b=resolve(node["left"]),resolve(node["right"])
        good=a.notna()&b.notna()&np.isfinite(a)&np.isfinite(b)
        ops={"gt":a>b,"lt":a<b,"gte":a>=b,"lte":a<=b}
        if op in ops:return ops[op]&good
        by_group=aligned["segment"].to_numpy()
        a_prior=a.groupby(by_group).shift()
        b_prior=b.groupby(by_group).shift()
        crossed=(a_prior<=b_prior)&(a>b) if op=="cross_up" else (a_prior>=b_prior)&(a<b)
        return crossed&good&a_prior.notna()&b_prior.notna()
    buy=evaluate(p["buy_rule"]).fillna(False)
    sell=evaluate(p["sell_rule"]).fillna(False)
    out=aligned.copy()
    out["signal"]=np.select([buy,sell],[1,-1],default=0)
    return out.set_index("decision")[["signal","atr14","segment"]]
