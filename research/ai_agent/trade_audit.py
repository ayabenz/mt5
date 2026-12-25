"""Read-only training-ledger diagnostics. Never optimize or promote a strategy."""
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

INPUT=Path("agent-input/training-four-arm-audit-v3.json")
OUTPUT=Path("agent-output/trade-audit.json")

def summarize_trades(trades, seed=20261225):
    if not isinstance(trades,list) or len(trades)>50000:
        raise ValueError("Invalid trade ledger size")
    pnl=[]
    r_multiples=[]
    reasons=Counter()
    years=defaultdict(lambda:{"trades":0,"net_pnl_idr":0.})
    longest=streak=0
    for t in trades:
        if not isinstance(t,dict):
            raise ValueError("Non-object trade")
        x=t.get("pnl_idr")
        ts=t.get("entry")
        reason=t.get("reason")
        if type(x) not in (int,float) or not math.isfinite(x):
            raise ValueError("Invalid profit value")
        if not isinstance(ts,str) or len(ts)<10 or not ("2023-01-01" <= ts[:10] < "2025-05-01"):
            raise ValueError("Out-of-training trade year")
        if not isinstance(reason,str) or len(reason)>64:
            raise ValueError("Invalid exit reason")
        if "realized_r_multiple" in t:
            rv=t["realized_r_multiple"]
            if type(rv) not in (int,float) or not math.isfinite(rv):
                raise ValueError("Invalid realized R multiple")
            r_multiples.append(float(rv))
        pnl.append(float(x))
        reasons[reason]+=1
        years[ts[:4]]["trades"]+=1
        years[ts[:4]]["net_pnl_idr"]+=float(x)
        streak=streak+1 if x<0 else 0
        longest=max(longest,streak)
    n=len(pnl)
    if not n:
        return {"trades":0,"status":"no_trades","strategy_approved":False}
    winners=[x for x in pnl if x>0]
    losers=[x for x in pnl if x<0]
    average_win=sum(winners)/len(winners) if winners else None
    average_loss=sum(losers)/len(losers) if losers else None
    break_even=(abs(average_loss)/(average_win+abs(average_loss))
                if average_win is not None and average_loss is not None else None)
    rng=random.Random(seed)
    # Descriptive IID bootstrap only: serial dependence may make this overconfident.
    sims=sorted(sum(rng.choices(pnl,k=n))/n for _ in range(1000))
    return {"trades":n,"status":"descriptive_training_only",
            "net_pnl_idr":round(sum(pnl),2),
            "mean_realized_r_multiple":round(sum(r_multiples)/len(r_multiples),6) if len(r_multiples)==n else None,
            "mean_pnl_idr":round(sum(pnl)/n,2),
            "win_fraction":sum(x>0 for x in pnl)/n,
            "mean_winning_trade_idr":round(average_win,2) if average_win is not None else None,
            "mean_losing_trade_idr":round(average_loss,2) if average_loss is not None else None,
            "break_even_win_fraction_at_observed_payoffs":round(break_even,6) if break_even is not None else None,
            "win_fraction_minus_break_even":round(sum(x>0 for x in pnl)/n-break_even,6) if break_even is not None else None,
            "longest_consecutive_loss":longest,
            "exit_reasons":dict(sorted(reasons.items())),
            "by_year":dict(sorted(years.items())),
            "mean_pnl_iid_bootstrap_95pct_idr":[round(sims[24],2),round(sims[974],2)],
            "bootstrap_warning":"IID descriptive interval, not a credible trading edge test.",
            "strategy_approved":False}

def audit(data):
    if data.get("holdout_untouched") is not True or data.get("training_only_no_validation_evaluated") is not True:
        raise ValueError("Training/holdout evidence guard failed")
    arms=data.get("arms")
    if not isinstance(arms,dict) or not 1<=len(arms)<=4:
        raise ValueError("Missing or oversized arm registry")
    result={}
    for name,arm in arms.items():
        ledger=arm.get("trade_ledger")
        if not isinstance(ledger,list) or len(ledger)!=arm.get("trades"):
            raise ValueError("Ledger count inconsistent with report")
        summary=summarize_trades(ledger)
        if type(arm.get("halted_by_total_dd")) is bool:
            summary["halted_by_total_dd"]=arm["halted_by_total_dd"]
        event=next((row.get("time") for row in arm.get("risk_events",[])
                    if row.get("type")=="max_10pct"),None)
        summary["observed_max_dd_event_utc"]=event
        yearly_signals=arm.get("m5_signals_by_year")
        if isinstance(yearly_signals,dict) and set(yearly_signals).issubset({"2023","2024","2025"}):
            summary["m5_signals_by_year"]={k:v for k,v in yearly_signals.items()
                if type(v) is int and v>=0}
        isolated=arm.get("isolated_years")
        if isinstance(isolated,dict) and set(isolated).issubset({"2023","2024","2025"}):
            summary["isolated_years"]=isolated
        result[name]=summary
    return {"status":"analyzed","training_only":True,"validation_evaluated":False,
            "holdout_evaluated":False,"strategy_approved":False,
            "arms":result,
            "training_m1_bars_by_year":data.get("training_m1_bars_by_year"),
            "m5_signals_unfiltered_by_year":data.get("m5_signals_unfiltered_by_year"),
            "risk_halt_limitation":"Once max 10% equity drawdown stops continuous simulation, later-year executed trades cannot establish signal or data absence.",
            "interpretation":"Descriptive evidence only; no parameter selection or deployment."}

def main():
    OUTPUT.parent.mkdir(exist_ok=True)
    if not INPUT.exists():
        out={"status":"unavailable","training_only":True,"strategy_approved":False,
             "reason":"Verified trade ledger artifact was not downloaded"}
    elif INPUT.stat().st_size>20_000_000:
        raise ValueError("Input exceeds bound")
    else:
        out=audit(json.loads(INPUT.read_text()))
    OUTPUT.write_text(json.dumps(out,allow_nan=False,indent=2))
    print("Trade audit:",out["status"])

if __name__=="__main__":
    main()
