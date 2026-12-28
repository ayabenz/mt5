"""Reviewed structurally diverse declarative research candidates.

AI failures cannot revert all research to historical RSI parameter sweeps.
These are hypotheses, never proven profit; no runtime code execution.
"""
import copy
import hashlib
import json
from strategy_lab import validate,candidate_id

def _ind(id,kind,frame,period,source="close"):
    return {"id":id,"kind":kind,"frame":frame,"period":period,"source":source}
def _term(ref):
    return {"ref":ref}
def _number(value):
    return {"value":value}
def _cmp(op,a,b):
    return {"op":op,"left":_term(a) if isinstance(a,str) else _number(a),
            "right":_term(b) if isinstance(b,str) else _number(b)}
def _group(*args):
    return {"op":"and","args":list(args)}

def reviewed_programs():
    # No claim of edge. Deliberately vary both entry mechanism and exit RR.
    programs=[
      ("momentum_roc_confirmation",
       [_ind("roc","roc","M5",14),_ind("h1trend","ema","H1",34)],
       _group(_cmp("cross_up","roc",0),_cmp("gt","close","h1trend")),
       _group(_cmp("cross_down","roc",0),_cmp("lt","close","h1trend")),
       {"sl_atr":1.0,"reward_risk":2.0}),
      ("bollinger_reentry",
       [_ind("upper","bollinger_upper","M5",24),
        _ind("lower","bollinger_lower","M5",24),
        _ind("regime","zscore","M15",40)],
       _group(_cmp("cross_up","close","lower"),_cmp("lt","regime",0)),
       _group(_cmp("cross_down","close","upper"),_cmp("gt","regime",0)),
       {"sl_atr":1.5,"reward_risk":1.25}),
      ("channel_breakout_trend",
       [_ind("hi","donchian_high","M5",30,"high"),
        _ind("lo","donchian_low","M5",30,"low"),
        _ind("htrend","ema","H1",60)],
       _group(_cmp("gt","close","hi"),_cmp("gt","close","htrend")),
       _group(_cmp("lt","close","lo"),_cmp("lt","close","htrend")),
       {"sl_atr":2.0,"reward_risk":2.5}),
      ("volatility_normalized_reversion",
       [_ind("mid","sma","M5",30),
        _ind("atrx","atr","M5",20)],
       _group(_cmp("cross_up","close","mid"),_cmp("lt","atrx","atr14")),
       _group(_cmp("cross_down","close","mid"),_cmp("lt","atrx","atr14")),
       {"sl_atr":1.0,"reward_risk":1.5}),
      ("fvg_retest_trend",
       [_ind("bull_gap","fvg_bull_retest","M5",12),
        _ind("bear_gap","fvg_bear_retest","M5",12),
        _ind("h1_ema","ema","H1",50)],
       _group(_cmp("gt","bull_gap",0.5),_cmp("gt","close","h1_ema")),
       _group(_cmp("gt","bear_gap",0.5),_cmp("lt","close","h1_ema")),
       {"sl_atr":1.5,"reward_risk":2.0}),
      ("liquidity_sweep_structure",
       [_ind("sweep_up","sweep_bull_reversal","M5",18),
        _ind("sweep_down","sweep_bear_reversal","M5",18),
        _ind("chop","choppiness","M15",14)],
       _group(_cmp("gt","sweep_up",0.5),_cmp("lt","chop",65)),
       _group(_cmp("gt","sweep_down",0.5),_cmp("lt","chop",65)),
       {"sl_atr":2.0,"reward_risk":1.5}),
      ("regime_aware_mean_reversion",
       [_ind("z","zscore","M5",24),
        _ind("chop","choppiness","M15",14),
        _ind("eff","efficiency_ratio","H1",20)],
       _group(_cmp("cross_up","z",-1.5),
              _cmp("gt","chop",55),_cmp("lt","eff",0.4)),
       _group(_cmp("cross_down","z",1.5),
              _cmp("gt","chop",55),_cmp("lt","eff",0.4)),
       {"sl_atr":1.5,"reward_risk":1.25}),
      ("volume_impulse_reversal",
       [_ind("vrel","volume_ratio","M5",24,"volume"),
        _ind("rsi","rsi","M5",14),
        _ind("trend","ema","M15",32)],
       _group(_cmp("gt","vrel",1.2),_cmp("cross_up","rsi",35),
              _cmp("lt","close","trend")),
       _group(_cmp("gt","vrel",1.2),_cmp("cross_down","rsi",65),
              _cmp("gt","close","trend")),
       {"sl_atr":1.5,"reward_risk":2.0}),
    ]
    # Independent implementations using existing causal formula grammar.
    def binary(op,left,right):
        return {"op":op,"left":_term(left) if isinstance(left,str) else _number(left),
                "right":_term(right) if isinstance(right,str) else _number(right)}
    def formula(name,node,period):
        return {**_ind(name,"formula","M5",period),"formula":node}
    programs.extend([
      ("macd_line_zero_cross_h1_regime",
       [_ind("fast","ema","M5",12),_ind("slow","ema","M5",26),
        formula("macdline",binary("sub","fast","slow"),26),
        _ind("htrend","ema","H1",50)],
       _group(_cmp("cross_up","macdline",0),_cmp("gt","close","htrend")),
       _group(_cmp("cross_down","macdline",0),_cmp("lt","close","htrend")),
       {"sl_atr":1.5,"reward_risk":2.0}),
      ("keltner_channel_breakout",
       [_ind("mid","ema","M5",20),_ind("atrx","atr","M5",20),
        formula("width",binary("mul","atrx",2.0),20),
        formula("upper",binary("add","mid","width"),20),
        formula("lower",binary("sub","mid","width"),20),
        _ind("eff","efficiency_ratio","H1",20)],
       _group(_cmp("cross_up","close","upper"),_cmp("gt","eff",0.3)),
       _group(_cmp("cross_down","close","lower"),_cmp("gt","eff",0.3)),
       {"sl_atr":2.0,"reward_risk":2.0}),
      ("rolling_volume_weighted_reversion",
       [formula("pv",binary("mul","close","volume"),24),
        formula("pvmean",{"op":"rolling_mean","arg":_term("pv"),"window":24},24),
        formula("vmean",{"op":"rolling_mean","arg":_term("volume"),"window":24},24),
        formula("vwmean",binary("div","pvmean","vmean"),24),
        _ind("chop","choppiness","M15",14)],
       _group(_cmp("cross_up","close","vwmean"),_cmp("gt","chop",55)),
       _group(_cmp("cross_down","close","vwmean"),_cmp("gt","chop",55)),
       {"sl_atr":1.0,"reward_risk":1.5}),
    ])
    programs=programs[:-7]+programs[-3:]+programs[-7:-3]
    for _,indicators,buy,sell,exit in programs:
        yield validate({"entry":"expression_v1","indicators":indicators,
            "buy_rule":buy,"sell_rule":sell,"exit":exit})


def expanded_programs():
    """Finite, reviewed structural hypotheses; no outcome-driven parameter fitting.

    Each family has independent signal logic, multiple causal time horizons,
    and a small predeclared exit grid. All candidates use the existing validator.
    """
    exits=((1.0,1.5),(1.5,2.0),(2.0,1.5),(2.0,2.5))
    for frame in ("M5","M15"):
        for period in (10,14,20,30,40,60):
            for regime in (20,35,50,80):
                families=[
                    # Break of prior market structure with higher-timeframe trend.
                    ([_ind("up","structure_break_up",frame,period),
                      _ind("down","structure_break_down",frame,period),
                      _ind("trend","ema","H1",regime)],
                     _group(_cmp("gt","up",0.5),_cmp("gt","close","trend")),
                     _group(_cmp("gt","down",0.5),_cmp("lt","close","trend"))),
                    # Momentum recovery inside a prevailing trend.
                    ([_ind("mom","rsi",frame,period),
                      _ind("trend","ema","H1",regime)],
                     _group(_cmp("cross_up","mom",50),_cmp("gt","close","trend")),
                     _group(_cmp("cross_down","mom",50),_cmp("lt","close","trend"))),
                    # Trend continuation confirmed by price efficiency.
                    ([_ind("fast","ema",frame,period),
                      _ind("slow","ema",frame,period*2),
                      _ind("eff","efficiency_ratio","H1",regime)],
                     _group(_cmp("cross_up","fast","slow"),_cmp("gt","eff",0.35)),
                     _group(_cmp("cross_down","fast","slow"),_cmp("gt","eff",0.35))),
                    # Range re-entry only in a choppy regime.
                    ([_ind("z","zscore",frame,period),
                      _ind("chop","choppiness","H1",regime)],
                     _group(_cmp("cross_up","z",-1.5),_cmp("gt","chop",55)),
                     _group(_cmp("cross_down","z",1.5),_cmp("gt","chop",55))),
                    # Prior channel breakout with relative volume confirmation.
                    ([_ind("hi","donchian_high",frame,period,"high"),
                      _ind("lo","donchian_low",frame,period,"low"),
                      _ind("vr","volume_ratio",frame,regime,"volume")],
                     _group(_cmp("cross_up","close","hi"),_cmp("gt","vr",1.25)),
                     _group(_cmp("cross_down","close","lo"),_cmp("gt","vr",1.25))),
                    # Liquidity sweep reversal in a non-trending regime.
                    ([_ind("up","sweep_bull_reversal",frame,period),
                      _ind("down","sweep_bear_reversal",frame,period),
                      _ind("eff","efficiency_ratio","H1",regime)],
                     _group(_cmp("gt","up",0.5),_cmp("lt","eff",0.35)),
                     _group(_cmp("gt","down",0.5),_cmp("lt","eff",0.35))),
                ]
                for indicators,buy,sell in families:
                    for sl,rr in exits:
                        yield validate({"entry":"expression_v1","indicators":indicators,
                            "buy_rule":buy,"sell_rule":sell,
                            "exit":{"sl_atr":sl,"reward_risk":rr}})

def select_champion(history):
    """Rank observed training shadow results for investigation, not promotion.

    The primary 2% results still own all validation decisions. Ranking
    penalizes sparse samples and repeats; no sample <30 is ranked.
    """
    options=[]
    for r in history:
        diag=r.get("shadow") or {}
        metrics=diag.get("result") or {}
        stat=diag.get("diagnosis") or {}
        n=metrics.get("trades")
        mean=(stat.get("realized_r") or {}).get("mean")
        dd=metrics.get("max_equity_drawdown_estimate")
        if (type(n) is not int or n<30 or type(mean) not in (int,float)
            or type(dd) not in (int,float) or not -10<mean<10 or dd<0):
            continue
        # Ranking cannot make negative expectancy positive.
        score=mean-0.1*min(dd,1.0)-2/(n**0.5)
        options.append((score,r["candidate"]))
    if not options:return None
    return copy.deepcopy(max(options,key=lambda x:x[0])[1])

def select_research_fallback(history,allowed,used_global=None,diagnostic_memory=None):
    """Prefer genuinely different strategy structures, then old safe catalog.

    Caller may give an empty allowed set, which must never be interpreted
    as permission to bypass the generation's reviewed entry grammar.
    """
    from strategy_plan import generate_options
    import random
    allowed=set(allowed or ())
    used=set(used_global or ())|{x.get("candidate_id") for x in history}
    novel=[p for p in reviewed_programs() if "expression_v1" in allowed
           and candidate_id(p) not in used]
    # Rotate across structural families by unique history state, not wall clock.
    seed=int(hashlib.sha256("|".join(sorted(x for x in used if x)).encode()).hexdigest()[:8],16)
    random.Random(seed).shuffle(novel)
    if novel:
        return novel[0],"Reviewed structurally distinct expression candidate; diagnostic-driven exploration"
    # If the current generation forbids expressions, honor the frozen grammar.
    options=[x for x in generate_options() if x["entry"] in allowed
             and candidate_id(x) not in used]
    random.Random(seed).shuffle(options)
    failures=set((diagnostic_memory or {}).get("by_family",{}))
    options.sort(key=lambda x:x["entry"] in failures)
    if options:
        return options[0],"Reviewed bounded legacy fallback; not a proven profitable signal"
    if "expression_v1" in allowed:
        expanded=[p for p in expanded_programs() if candidate_id(p) not in used]
        if expanded:
            random.Random(seed).shuffle(expanded)
            return expanded[0],"Expanded reviewed causal structural family; fixed training-only exit grid"
    raise ValueError("No approved unused hypotheses; reviewed grammar exhausted")
