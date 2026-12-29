#!/usr/bin/env python3
"""V5.7 historical first passage by setup, NOT broker orders or entry-zone fills."""
import argparse,csv,json,math
from collections import Counter,defaultdict,deque
from pathlib import Path

KINDS=("MAIN","COUNTER","ALT")
def main_engine(ticks,events,ticksize,precise_levels=None):
 if ticksize<=0:raise ValueError("Invalid tick size")
 with open(events,encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
 if not rows:raise ValueError("No P0 events")
 signals=[];prevseq=0;last=0;ids=set();early=0
 for r in rows:
  seq=int(r["event_seq"]);t=int(r["tick_time_msc"])
  if seq!=prevseq+1 or t<last:raise ValueError("P0 event integrity failure")
  prevseq=seq;last=t
  if r["kind"]=="EARLY" and r["phase"]=="WARNING":early+=1
  if r["kind"] not in KINDS or r["phase"]!="ACTIVATED":continue
  sid=r["setup_id"];d=int(r["direction"])
  if not sid or sid in ids or d not in (-1,1):raise ValueError("Invalid setup ID/direction")
  ids.add(sid)
  sl,tp1,tp2=(float(r[k]) for k in ("sl","tp1","tp2"))
  if not all(math.isfinite(x) and x>0 for x in (sl,tp1,tp2)):raise ValueError("Nonfinite/invalid level")
  if not ((sl<tp1<tp2) if d==1 else (tp2<tp1<sl)):raise ValueError("Misordered levels")
  signals.append(dict(setup_id=sid,kind=r["kind"],direction=d,activation_msc=t,
    bar_time=r["bar_time"],origin_id=r.get("origin_id",""),sl=sl,tp1=tp1,tp2=tp2,
    first_tick_msc=None,tp1_msc=None,sl_msc=None,tp2_msc=None,
    exit_msc=None,exit_status=None,boundary_ambiguous=False,
    ticks_observed=0))
 if not signals:raise ValueError("No actionable activations")
 if precise_levels:
  indexed=defaultdict(deque);total_precise=0;max_delta=0.0
  with open(precise_levels,encoding="utf-8-sig",newline="") as f:
   for r in csv.DictReader(f):
    if r["phase"]!="ACTIVATED" or r["kind"] not in KINDS:continue
    indexed[(r["kind"],int(r["direction"]),int(r["tick_time_msc"]))].append(r)
    total_precise+=1
  if total_precise!=len(signals):
   raise ValueError("P2 precise activation count mismatches P0 events")
  for s in signals:
   key=(s["kind"],s["direction"],s["activation_msc"])
   if not indexed[key]:raise ValueError("P2 as-of oracle activation missing: "+str(key))
   p=indexed[key].popleft()
   for level in ("sl","tp1","tp2"):
    value=float(p[level]);delta=abs(s[level]-value)
    max_delta=max(max_delta,delta)
    if not math.isfinite(value) or delta>ticksize/2+1e-6:
     raise ValueError("P0/P2 level numerical mismatch: "+str(key)+" "+level)
    s[level]=value
  if any(indexed.values()):raise ValueError("Unconsumed duplicate precise-level activations")
  level_source="P2_ASOF_EIGHT_DECIMAL_PARITY_VERIFIED"
 else:
  max_delta=None
  level_source="P0_TWO_DECIMAL_LEVELS_ONLY"

 queue=[];idx=0;nticks=0;previous=-1;end=None;start=None
 with open(ticks,encoding="utf-8-sig",newline="") as f:
  reader=csv.DictReader(f)
  if not {"time_msc","bid","ask"}.issubset(reader.fieldnames or []):raise ValueError("Missing quote fields")
  for r in reader:
   t=int(r["time_msc"]);bid=float(r["bid"]);ask=float(r["ask"])
   if t<previous or not(0<bid<=ask and math.isfinite(bid) and math.isfinite(ask)):
    raise ValueError("Unsorted or invalid quote")
   previous=t;end=t;nticks+=1
   if start is None:start=t
   # Signal is available only AFTER activation tick; equal milliseconds never count.
   while idx<len(signals) and signals[idx]["activation_msc"]<t:
    queue.append(signals[idx]);idx+=1
   remaining=[]
   for s in queue:
    px=bid if s["direction"]==1 else ask
    s["ticks_observed"]+=1
    if s["first_tick_msc"] is None:s["first_tick_msc"]=t
    if any(abs(px-s[level])<=(1e-7 if precise_levels else ticksize/2+1e-10) for level in ("sl","tp1","tp2")):
     s["boundary_ambiguous"]=True
    slhit=px<=s["sl"] if s["direction"]==1 else px>=s["sl"]
    t1hit=px>=s["tp1"] if s["direction"]==1 else px<=s["tp1"]
    t2hit=px>=s["tp2"] if s["direction"]==1 else px<=s["tp2"]
    if t1hit and s["tp1_msc"] is None:s["tp1_msc"]=t
    if slhit:
     s["sl_msc"]=t;s["exit_msc"]=t
     s["exit_status"]="TP1_THEN_SL" if s["tp1_msc"] is not None else "SL_BEFORE_TP1"
    elif t2hit:
     s["tp2_msc"]=t;s["exit_msc"]=t;s["exit_status"]="TP2_REACHED"
    else:remaining.append(s)
   queue=remaining
 if not nticks or signals[-1]["activation_msc"]>end:raise ValueError("Tick coverage inadequate")
 results=Counter();breakdowns={};horizons={}
 for s in signals:
  s["exit_status"]=s["exit_status"] or "CENSORED_END_OF_DATA"
  s["first_level"]="SL" if s["exit_status"]=="SL_BEFORE_TP1" else ("TP1" if s["tp1_msc"] is not None else "NONE")
  s["tp1_minutes"]=(s["tp1_msc"]-s["activation_msc"])/60000 if s["tp1_msc"] is not None else None
  s["exit_minutes"]=(s["exit_msc"]-s["activation_msc"])/60000 if s["exit_msc"] is not None else None
  results[s["exit_status"]]+=1
 for kind in KINDS:
  subset=[s for s in signals if s["kind"]==kind]
  breakdowns[kind]={"signals":len(subset),
   "outcomes":dict(Counter(s["exit_status"] for s in subset)),
   "tp1_touched":sum(s["tp1_msc"] is not None for s in subset),
   "tp2_touched":sum(s["tp2_msc"] is not None for s in subset),
   "sl_touched":sum(s["sl_msc"] is not None for s in subset),
   "half_tick_boundary_ambiguous":sum(s["boundary_ambiguous"] for s in subset)}
 for hours in (1,4,24):
  outcomes=Counter()
  for s in signals:
   horizon=s["activation_msc"]+hours*3600000
   tp2=s["tp2_msc"] is not None and s["tp2_msc"]<=horizon
   tp1=s["tp1_msc"] is not None and s["tp1_msc"]<=horizon
   sl=s["sl_msc"] is not None and s["sl_msc"]<=horizon
   value=("TP2" if tp2 else "TP1_THEN_SL" if tp1 and sl else
      "SL_BEFORE_TP1" if sl else "TP1_ONLY" if tp1 else
      "NO_TOUCH" if end>=horizon else "CENSORED")
   outcomes[value]+=1
   s[str(hours)+"h"]=value
  horizons[str(hours)+"h"]=dict(outcomes)
 summary={"status":"V57_SIGNAL_FIRST_PASSAGE_NOT_FILLED_TRADES",
  "ticks":nticks,"setups":len(signals),"early_warnings_excluded":early,
  "tick_size":ticksize,"level_source":level_source,"max_p0_vs_p2_price_delta":max_delta,"sample_first_tick_msc":start,"sample_last_tick_msc":end,
  "outcomes":dict(results),"by_kind":breakdowns,"horizons":horizons,
  "tp1_touched":sum(s["tp1_msc"] is not None for s in signals),
  "tp2_touched":sum(s["tp2_msc"] is not None for s in signals),
  "sl_touched":sum(s["sl_msc"] is not None for s in signals),
  "half_tick_level_ambiguous":sum(s["boundary_ambiguous"] for s in signals),
  "method":"Evaluate each signal independently on strictly post-activation real BID for BUY or ASK for SELL; TP1 milestone; SL/TP2 terminal; no requirement to enter order at zone.",
  "limitations":["Precise P2 as-of levels are matched to P0 activations to half-tick tolerance when --replay-levels is supplied; otherwise P0 levels rounded to symbol digits are less certain.",
   "No order entry, no position fill, no PnL, no commission or news filter: signal outcome only.",
   "Censored at period end, not a loss or win.",
   "If price gaps past a level, first observed quote establishes first-passage order."]}
 return summary,signals

def cli():
 p=argparse.ArgumentParser()
 for k in ("ticks","events","summary","signals"):p.add_argument("--"+k,required=True)
 p.add_argument("--tick-size",type=float,default=.01)
 p.add_argument("--replay-levels",default=None)
 a=p.parse_args()
 summary,signals=main_engine(a.ticks,a.events,a.tick_size,a.replay_levels)
 Path(a.summary).parent.mkdir(parents=True,exist_ok=True)
 Path(a.summary).write_text(json.dumps(summary,indent=2),encoding="utf8")
 keys=["setup_id","kind","direction","activation_msc","bar_time","origin_id","sl","tp1","tp2",
   "first_tick_msc","tp1_msc","sl_msc","tp2_msc","exit_msc","exit_status","first_level",
   "tp1_minutes","exit_minutes","ticks_observed","boundary_ambiguous","1h","4h","24h"]
 with open(a.signals,"w",encoding="utf8",newline="") as f:
  w=csv.DictWriter(f,fieldnames=keys);w.writeheader()
  for s in signals:w.writerow({k:s.get(k) for k in keys})
 print(json.dumps(summary,indent=2))
if __name__=="__main__":cli()
