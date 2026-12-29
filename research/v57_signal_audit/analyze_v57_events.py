#!/usr/bin/env python3
"""Descriptive V5.7 event audit. NOT a trade simulator."""
import argparse,csv,json,statistics
from collections import Counter
from datetime import datetime,timedelta
REQUIRED={"tick_time","bar_time","symbol","kind","direction","phase","origin","zone_low","zone_high","sl","tp1","tp2","bid","ask","spread"}
KINDS={"MAIN","COUNTER","ALT","EARLY"}
def audit(path,horizon):
 with open(path,encoding="utf-8-sig",newline="") as h:
  reader=csv.DictReader(h)
  if not REQUIRED.issubset(reader.fieldnames or []):
   raise ValueError("CSV columns missing: "+str(sorted(REQUIRED-set(reader.fieldnames or []))))
  rows=list(reader)
 for row in rows:
  if row["kind"] not in KINDS:raise ValueError("Unexpected kind")
  row["ts"]=datetime.strptime(row["tick_time"],"%Y.%m.%d %H:%M:%S")
 rows.sort(key=lambda r:r["ts"])
 counts=Counter((r["kind"],r["phase"]) for r in rows)
 warnings=[r for r in rows if r["kind"]=="EARLY" and r["phase"]=="WARNING"]
 main=[r for r in rows if r["kind"]=="MAIN" and r["phase"]=="ACTIVATED"]
 lags=[]
 for w in warnings:
  candidates=[m for m in main if m["symbol"]==w["symbol"] and m["direction"]==w["direction"] and w["ts"]<=m["ts"]<=w["ts"]+timedelta(minutes=horizon)]
  if candidates: lags.append((candidates[0]["ts"]-w["ts"]).total_seconds()/60)
 return {"status":"OBSERVED_EVENTS_ONLY","events":len(rows),"counts":{k+"/"+p:n for (k,p),n in sorted(counts.items())},
         "early_warnings":len(warnings),"early_to_main":len(lags),
         "early_to_main_rate":len(lags)/len(warnings) if warnings else None,
         "early_to_main_median_lag_minutes":statistics.median(lags) if lags else None,
         "horizon_minutes":horizon,
         "note":"No executions, no PF, no win-rate; do not interpret a signal as a fill."}
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("csv");p.add_argument("--early-horizon-minutes",type=int,default=60);a=p.parse_args()
 if a.early_horizon_minutes<0:raise ValueError("Horizon must be nonnegative")
 print(json.dumps(audit(a.csv,a.early_horizon_minutes),indent=2))
