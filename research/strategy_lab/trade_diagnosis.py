"""Auditable trade-level diagnosis from already-executed training simulations.

Never infers profitability from sparse data or modifies risk settings.
Only aggregate statistics are persisted; no raw price data or trade ledger.
"""
import math
from collections import Counter,defaultdict

def _number(value):
    if isinstance(value,bool) or not isinstance(value,(float,int)) or not math.isfinite(value):
        return None
    return round(float(value),6)

def analyze(result):
    if not isinstance(result,dict) or not isinstance(result.get("trade_ledger"),list):
        raise ValueError("Simulator trade ledger required for diagnosis")
    ledger=result["trade_ledger"]
    if len(ledger)!=result.get("trades"):
        raise ValueError("Trade count inconsistent")
    reasons=Counter()
    dirs=defaultdict(list)
    hours=defaultdict(list)
    sessions=defaultdict(list)
    atr_observations=[]
    r_values=[]
    win_streak=loss_streak=max_loss_streak=0
    same_bar=0
    for trade in ledger:
        pnl=trade.get("pnl_idr")
        multiple=trade.get("realized_r_multiple")
        hour=trade.get("entry_hour_utc")
        direction=trade.get("direction")
        if (_number(pnl) is None or _number(multiple) is None
            or direction not in (-1,1) or type(hour) is not int or hour not in range(24)):
            raise ValueError("Invalid trade diagnostic fields")
        reason=trade.get("reason")
        if reason not in ("stop","take"):
            raise ValueError("Unknown exit reason")
        reasons[reason]+=1
        dirs["buy" if direction==1 else "sell"].append(float(multiple))
        hours[str(hour)].append(float(multiple))
        # Fixed UTC buckets, deliberately not optimized against future profits.
        session=("asia_00_07" if hour<8 else "europe_08_15" if hour<16
                 else "us_16_23")
        sessions[session].append(float(multiple))
        atr=trade.get("entry_atr14")
        if _number(atr) is not None and atr>0:
            atr_observations.append((float(atr),float(multiple)))
        r_values.append(float(multiple))
        same_bar+=int(trade.get("exit_on_entry_bar") is True)
        if pnl<0:
            loss_streak+=1
            win_streak=0
            max_loss_streak=max(max_loss_streak,loss_streak)
        else:
            win_streak+=1
            loss_streak=0
    n=len(ledger)
    def group(values):
        return {"trades":len(values),
                "avg_r":_number(sum(values)/len(values)) if values else None,
                "positive_r_rate":_number(sum(v>0 for v in values)/len(values)) if values else None}
    hours_sorted=sorted(hours.items(),key=lambda v:int(v[0]))
    # These ATR thirds are descriptive in-sample partitions, NEVER proposed
    # as threshold parameters or treated as out-of-sample evidence.
    atr_regimes={}
    if atr_observations:
        all_atr=sorted(a for a,_ in atr_observations)
        low=all_atr[(len(all_atr)-1)//3]
        high=all_atr[2*(len(all_atr)-1)//3]
        for name,values in (
            ("low", [r for a,r in atr_observations if a<=low]),
            ("mid", [r for a,r in atr_observations if low<a<=high]),
            ("high",[r for a,r in atr_observations if a>high])):
            atr_regimes[name]=group(values)
    
    rejected=result.get("rejected",{})
    if not isinstance(rejected,dict) or any(type(v) is not int or v<0 for v in rejected.values()):
        raise ValueError("Invalid rejection counters")
    risk_events=result.get("risk_events",[])
    risk_categories=Counter(e.get("type") for e in risk_events)
    known={"daily_5pct","max_10pct"}
    if not set(risk_categories).issubset(known):
        raise ValueError("Unknown risk event")
    if not n:
        primary="no_executed_trades"
    elif result.get("halted_by_total_dd") is True:
        primary="total_drawdown_halt"
    elif n<30:
        primary="insufficient_trade_sample"
    elif sum(r_values)/n<=0:
        primary="negative_realized_expectancy"
    else:
        primary="positive_training_expectancy_unverified"
    # Causal hypotheses, NOT proven root causes.
    hypotheses=[]
    if n<300:hypotheses.append("insufficient_trades_for_independent_inference")
    if n and reasons["stop"]>reasons["take"]:
        hypotheses.append("stop_exits_exceed_targets")
    if result.get("halted_by_total_dd") is True:
        hypotheses.append("max_drawdown_protection_triggered")
    if rejected.get("spread",0)>0:
        hypotheses.append("spread_filter_rejected_signals")
    if same_bar:
        hypotheses.append("entry_minute_exit_microstructure_sensitive")
    return {"schema_version":1,
            "trade_count":n,
            "primary_observation":primary,
            "hypotheses_not_proven_causes":hypotheses,
            "realized_r":{"mean":group(r_values)["avg_r"],
                          "positive_rate":group(r_values)["positive_r_rate"],
                          "min":_number(min(r_values)) if r_values else None,
                          "max":_number(max(r_values)) if r_values else None},
            "exit_reasons":dict(sorted(reasons.items())),
            "by_direction":{k:group(dirs[k]) for k in ("buy","sell")},
            "by_entry_hour_utc":{k:group(v) for k,v in hours_sorted},
            "by_fixed_utc_session":{k:group(sessions[k]) for k in
                ("asia_00_07","europe_08_15","us_16_23")},
            "by_descriptive_atr_tercile":atr_regimes,
            "atr_buckets_not_for_selection":True,
            "longest_consecutive_loss_count":max_loss_streak,
            "entry_bar_exit_count":same_bar,
            "gap_stop_count":int(result.get("gap_stops",0)),
            "rejected":dict(sorted(rejected.items())),
            "risk_events":dict(sorted(risk_categories.items())),
            "min_trade_count_for_gate":300,
            "training_only":True,
            "cannot_establish_causality":True}

def check_diagnosis(report):
    diagnosis=report.get("diagnosis")
    if not isinstance(diagnosis,dict) or diagnosis.get("schema_version")!=1:
        raise ValueError("Missing trade-level diagnosis")
    r=report.get("candidate_result",{})
    if (diagnosis.get("trade_count")!=r.get("trades")
        or diagnosis.get("training_only") is not True
        or diagnosis.get("cannot_establish_causality") is not True):
        raise ValueError("Diagnosis provenance mismatch")
    return diagnosis
