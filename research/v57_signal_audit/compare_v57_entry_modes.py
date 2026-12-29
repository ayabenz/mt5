#!/usr/bin/env python3
"""Compare V5.7 MARKET post-signal vs executable pullback-zone entry, tick-by-tick.
Independent per-signal diagnostic; NOT live broker fills or portfolio backtest.
"""
import argparse,csv,json,math
from pathlib import Path
from collections import Counter,defaultdict,deque

KINDS=("MAIN","COUNTER","ALT")
def load(events,precise,tick_size):
    with open(events,encoding="utf-8-sig",newline="") as f:src=list(csv.DictReader(f))
    if precise:
        with open(precise,encoding="utf-8-sig",newline="") as f:all_levels=list(csv.DictReader(f))
    else:
        all_levels=src
    idx=defaultdict(deque)
    for r in all_levels:
        if r["phase"]=="ACTIVATED" and r["kind"] in KINDS:
            idx[(r["kind"],int(r["direction"]),int(r["tick_time_msc"]))].append(r)
    signals=[]
    for r in src:
        if r["kind"] not in KINDS or r["phase"]!="ACTIVATED":continue
        key=(r["kind"],int(r["direction"]),int(r["tick_time_msc"]))
        if not idx[key]:raise ValueError("Missing high precision event "+str(key))
        precise_row=idx[key].popleft()
        levels={}
        for field in ("zone_low","zone_high","sl","tp1","tp2"):
            x=float(precise_row[field]);y=float(r[field])
            if not math.isfinite(x) or abs(x-y)>tick_size/2+1e-6:
                raise ValueError("Indicator numerical level parity failure "+str(key)+"/"+field)
            levels[field]=x
        if not (levels["zone_low"]<levels["zone_high"]):raise ValueError("Invalid zone")
        d=int(r["direction"])
        if not ((levels["sl"]<levels["tp1"]<levels["tp2"]) if d==1 else
                (levels["tp2"]<levels["tp1"]<levels["sl"])):
            raise ValueError("Nonmonotonic signal levels")
        signals.append(dict(setup_id=r["setup_id"],kind=r["kind"],direction=d,
          activation_msc=int(r["tick_time_msc"]),bar_time=r["bar_time"],**levels))
    if any(idx.values()):raise ValueError("Extra precise activations")
    if not signals:raise ValueError("No signals")
    return signals

def begin(s,mode,t,bid,ask,slippage,cost,coeff,expiry):
    d=s["direction"];entry=(ask+slippage if d==1 else bid-slippage)
    close_side=bid if d==1 else ask
    if mode=="zone" and not(s["zone_low"]<=entry<=s["zone_high"]):
        if (close_side<=s["sl"] if d==1 else close_side>=s["sl"]):
            s["status"]="PRE_ENTRY_SL";return True
        if (close_side>=s["tp2"] if d==1 else close_side<=s["tp2"]):
            s["status"]="PRE_ENTRY_TP2";return True
        return False
    # Do not pretend to be filled if stop or target is invalid at market entry.
    if not ((s["sl"]<close_side<s["tp2"]) if d==1 else
            (s["tp2"]<close_side<s["sl"])):
        s["status"]="INVALID_AT_ENTRY";return True
    if not ((s["sl"]<entry<s["tp2"]) if d==1 else
            (s["tp2"]<entry<s["sl"])):
        s["status"]="INVALID_EXECUTABLE_ENTRY";return True
    risk=(entry-s["sl"])*d
    if risk<=0:raise ValueError("Nonpositive stop risk")
    s.update(status="OPEN",entry_msc=t,entry=entry,initial_risk_price=risk,
      tp1_msc=None,exit_msc=None,exit=None,net_r=None,
      commission_r=cost*2/(coeff*risk))
    return True

def observe(s,t,bid,ask,slippage,expiry):
    d=s["direction"]
    px=bid if d==1 else ask
    if (px>=s["tp1"] if d==1 else px<=s["tp1"]) and s["tp1_msc"] is None:
        s["tp1_msc"]=t
    sl=(px<=s["sl"] if d==1 else px>=s["sl"])
    tp2=(px>=s["tp2"] if d==1 else px<=s["tp2"])
    timeout=t>=s["entry_msc"]+expiry
    if sl or tp2 or timeout:
        executable_exit=(bid-slippage if d==1 else ask+slippage)
        s["exit_msc"]=t;s["exit"]=executable_exit
        s["status"]=("TP2" if tp2 else
              "TP1_THEN_SL" if sl and s["tp1_msc"] is not None else
              "SL" if sl else "TIMEOUT")
        s["net_r"]=((executable_exit-s["entry"])*d/s["initial_risk_price"]
                    -s["commission_r"])
        return True
    return False

def compare(ticks,events,precise,tick_size,expiry_hours,slippage,commission,coeff):
    if expiry_hours<=0 or coeff<=0 or slippage<0 or commission<0:raise ValueError("Invalid parameters")
    setups=load(events,precise,tick_size)
    expiry=int(expiry_hours*3600000)
    variants={mode:[dict(signal,mode=mode,status="PENDING",entry_msc=None,
                          tp1_msc=None,exit_msc=None,net_r=None)
                    for signal in setups] for mode in ("market","zone")}
    queues={mode:[] for mode in variants}
    indexes={mode:0 for mode in variants}
    previous=-1;total=0;end=0
    with open(ticks,encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        for row in reader:
            t=int(row["time_msc"]);bid=float(row["bid"]);ask=float(row["ask"])
            if t<previous or not(0<bid<=ask and math.isfinite(bid) and math.isfinite(ask)):
                raise ValueError("Invalid historical quote/order")
            previous=t;end=t;total+=1
            for mode in variants:
                seq=variants[mode];ix=indexes[mode]
                # Tick sharing the activation millisecond is NOT executable.
                while ix<len(seq) and seq[ix]["activation_msc"]<t:
                    queues[mode].append(seq[ix]);ix+=1
                indexes[mode]=ix
                open_items=[]
                for s in queues[mode]:
                    if s["status"]=="PENDING":
                        if t>s["activation_msc"]+expiry:
                            s["status"]="NO_ENTRY_TIMEOUT"
                        else:
                            begin(s,mode,t,bid,ask,slippage,commission,coeff,expiry)
                    elif s["status"]=="OPEN":
                        observe(s,t,bid,ask,slippage,expiry)
                    if s["status"] in ("PENDING","OPEN"):open_items.append(s)
                queues[mode]=open_items
    if end<=setups[-1]["activation_msc"]:raise ValueError("No post-activation tick coverage")
    summary={"status":"OFFLINE_PAIRED_ENTRY_COMPARISON_NOT_BROKER_EXECUTION",
       "signals":len(setups),"quotes":total,"expiry_hours":expiry_hours,
       "source_levels":"P2_PRECISE" if precise else "P0_ROUNDED_LEVELS",
       "adverse_slippage_price_per_side":slippage,
       "commission_per_lot_per_side":commission,
       "account_profit_per_lot_per_one_price_unit":coeff,
       "rules":"Independent candidate trade per signal. Market fills ASK BUY/BID SELL on next later millisecond. Zone fills only executable ASK BUY/BID SELL inside indicator zone. Both require valid SL/TP at fill. SL and TP2 terminal, TP1 milestone. No entry after 24h, exit timeout after 24h. Spread from Exness quotes.",
       "restrictions":["No real order execution, commission is scenario not native account tariff.",
       "No one-position portfolio filter, news filter, session filter, or account drawdown protections.",
       "Partial fills, stops/freeze execution and broker slip are not modeled.",
       "Timeout or no-entry candidates are not counted as wins or losses."]}
    for mode,seq in variants.items():
        for s in seq:
            if s["status"]=="PENDING":s["status"]="CENSORED_UNFILLED_DATA_END"
            elif s["status"]=="OPEN":s["status"]="CENSORED_OPEN_DATA_END"
        status=Counter(s["status"] for s in seq)
        entered=[s for s in seq if s["entry_msc"] is not None]
        closed=[s for s in entered if s["net_r"] is not None]
        winners=[s for s in closed if s["net_r"]>0]
        gross_pos=sum(s["net_r"] for s in closed if s["net_r"]>0)
        gross_neg=-sum(s["net_r"] for s in closed if s["net_r"]<0)
        bykind={}
        for kind in KINDS:
            sub=[s for s in seq if s["kind"]==kind]
            bykind[kind]={"signals":len(sub),"entered":sum(s["entry_msc"] is not None for s in sub),
               "tp2":sum(s["status"]=="TP2" for s in sub),
               "tp1":sum(s["tp1_msc"] is not None for s in sub),
               "sl_before_tp1":sum(s["status"]=="SL" for s in sub),
               "tp1_then_sl":sum(s["status"]=="TP1_THEN_SL" for s in sub)}
        summary[mode]={"events":dict(status),"entered":len(entered),"closed":len(closed),
          "entered_pct":round(100*len(entered)/len(seq),2),
          "tp1_of_entered":sum(s["tp1_msc"] is not None for s in entered),
          "tp2_of_entered":sum(s["status"]=="TP2" for s in entered),
          "mean_r_closed":round(sum(s["net_r"] for s in closed)/len(closed),5) if closed else None,
          "sum_r_closed":round(sum(s["net_r"] for s in closed),5),
          "positive_r_closed":len(winners),
          "profit_factor_net_r":round(gross_pos/gross_neg,5) if gross_neg else None,
          "by_kind":bykind}
    return summary,variants

def main():
    p=argparse.ArgumentParser()
    for name in ("ticks","events","summary","detail"):p.add_argument("--"+name,required=True)
    p.add_argument("--replay-levels",default=None)
    p.add_argument("--tick-size",type=float,default=.01)
    p.add_argument("--expiry-hours",type=float,default=24)
    p.add_argument("--slippage",type=float,default=.02)
    p.add_argument("--commission",type=float,default=3.5)
    p.add_argument("--profit-per-lot-price-unit",type=float,default=100)
    a=p.parse_args()
    summary,variants=compare(a.ticks,a.events,a.replay_levels,a.tick_size,a.expiry_hours,
                            a.slippage,a.commission,a.profit_per_lot_price_unit)
    Path(a.summary).parent.mkdir(parents=True,exist_ok=True)
    Path(a.summary).write_text(json.dumps(summary,indent=2),encoding="utf-8")
    fields=["setup_id","kind","direction","activation_msc","mode","status","entry_msc","entry",
            "tp1_msc","exit_msc","exit","net_r","sl","tp1","tp2","zone_low","zone_high"]
    with open(a.detail,"w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for mode in ("market","zone"):
            for s in variants[mode]:
                w.writerow({k:s.get(k) for k in fields})
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
