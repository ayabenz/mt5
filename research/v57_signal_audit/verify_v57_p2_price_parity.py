#!/usr/bin/env python3
"""Strict price/level/bar-time parity for oracle P0 vs independent P2 activation replay."""
import argparse,csv,json,datetime
from collections import defaultdict
from pathlib import Path
def rows(path):
 with open(path,encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def key(r):return (r["kind"],int(r["direction"]),r["phase"],int(r["tick_time_msc"]))
def oracle_bar_seconds(s):
 dt=datetime.datetime.strptime(s,"%Y.%m.%d %H:%M:%S").replace(tzinfo=datetime.timezone.utc)
 return int(dt.timestamp())
def validate(pred_path,observed_path,tolerance):
 predicted=[r for r in rows(pred_path) if r["phase"] in ("ACTIVATED","WARNING")]
 observed=[r for r in rows(observed_path) if r["phase"] in ("ACTIVATED","WARNING")]
 buckets=defaultdict(list)
 for r in observed:buckets[key(r)].append(r)
 issues=[];matched=0
 for p in predicted:
  k=key(p)
  if not buckets[k]:
   issues.append({"kind":"UNEXPECTED_PREDICTION","signal":str(k)});continue
  o=buckets[k].pop(0)
  if int(p["bar_time"])!=oracle_bar_seconds(o["bar_time"]):
   issues.append({"kind":"BAR_TIME_MISMATCH","signal":str(k),"pred":p["bar_time"],"oracle":o["bar_time"]})
  if p["phase"]=="ACTIVATED":
   for col in ("zone_low","zone_high","sl","tp1","tp2"):
    if abs(float(p[col])-float(o[col]))>tolerance:
     issues.append({"kind":"LEVEL_MISMATCH","signal":str(k),"field":col,
      "predicted":p[col],"oracle":o[col]})
  matched+=1
 for k,unmatched in buckets.items():
  if unmatched:issues.append({"kind":"MISSING_PREDICTION","signal":str(k),"n":len(unmatched)})
 return {"status":"PASS" if not issues else "FAILED",
   "matched":matched,"predicted":len(predicted),"oracle":len(observed),
   "price_tolerance":tolerance,"differences":issues[:100],"unreported_differences":max(0,len(issues)-100)}
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--replay",required=True)
 p.add_argument("--oracle",required=True);p.add_argument("--report",required=True)
 p.add_argument("--tolerance",type=float,default=.00501)
 a=p.parse_args();r=validate(a.replay,a.oracle,a.tolerance)
 Path(a.report).write_text(json.dumps(r,indent=2),encoding="utf-8")
 print(json.dumps({k:v for k,v in r.items() if k!="differences"},indent=2))
 if r["status"]!="PASS":raise SystemExit("P2_LEVEL_AND_BAR_PARITY_FAILED")
