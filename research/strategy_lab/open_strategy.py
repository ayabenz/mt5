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
       "volume_sma","volume_ratio","atr"}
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

def validate_program(candidate):
    if not _strict_keys(candidate,CANDIDATE_KEYS) or candidate["entry"]!="expression_v1":
        raise ValueError("Expression candidate must have the exact schema")
    indicators=candidate["indicators"]
    if type(indicators) is not list or not 1<=len(indicators)<=MAX_INDICATORS:
        raise ValueError("Indicator count outside safe range")
    known=set(PRICE_SOURCES)|{"atr14"}
    checked=[]
    for spec in indicators:
        if not _strict_keys(spec,{"id","kind","frame","period","source"}):
            raise ValueError("Unexpected indicator fields")
        i,k,tf,period,source=(spec[x] for x in ("id","kind","frame","period","source"))
        if (type(i) is not str or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,30}",i)
            or i in known or k not in KINDS or tf not in FRAMES
            or type(period) is not int or not 2<=period<=240 or source not in PRICE_SOURCES):
            raise ValueError("Invalid indicator specification")
        known.add(i)
        checked.append({"id":i,"kind":k,"frame":tf,"period":period,"source":source})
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

def _series(frame,spec):
    kind,period=spec["kind"],spec["period"]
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
    if kind=="atr":
        def calc(g):
            previous=g.bid_close.shift()
            tr=pd.concat([g.bid_high-g.bid_low,
                (g.bid_high-previous).abs(),(g.bid_low-previous).abs()],axis=1).max(axis=1)
            return tr.ewm(alpha=1/period,adjust=False,min_periods=period).mean()
        return frame.groupby("segment",group_keys=False).apply(calc,include_groups=False).reindex(frame.index)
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
        for spec in configured:
            higher[spec["id"]]=_series(higher,spec)
        higher=higher[["segment"]+[s["id"] for s in configured]]
        higher["available"]=higher.index+pd.Timedelta(minutes=duration)
        aligned=pd.merge_asof(aligned.sort_values("decision"),higher.sort_values("available"),
            left_on="decision",right_on="available",by="segment",direction="backward",
            tolerance=pd.Timedelta(hours=4)).drop(columns=["available","segment_y"],errors="ignore")
        if "segment_x" in aligned:aligned=aligned.rename(columns={"segment_x":"segment"})
        for spec in configured:
            values[spec["id"]]=aligned[spec["id"]]
    for spec in p["indicators"]:
        if spec["frame"]=="M5":
            values[spec["id"]]=_series(m5,spec)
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
