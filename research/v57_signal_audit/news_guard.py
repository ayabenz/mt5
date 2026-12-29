#!/usr/bin/env python3
"""Fail-closed UTC news schedule; official US macro subset only, NOT exhaustive high-impact calendar."""
import argparse,csv,json
from datetime import datetime,timezone,timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.parse import urlsplit

OFFICIAL={"bls.gov","www.bls.gov","bea.gov","www.bea.gov","federalreserve.gov","www.federalreserve.gov"}
class USDNews:
    def __init__(self,path):
        if not path:raise ValueError("Historical USD news schedule required, cannot silently disable")
        with open(path,newline="",encoding="utf-8-sig") as f:
            rows=list(csv.DictReader(f))
        required={"event_time_et","currency","impact","category","source_url"}
        if not rows or not required.issubset(rows[0]):
            raise ValueError("Historical news calendar missing required source columns")
        events=[]
        for r in rows:
            if r["currency"]!="USD" or r["impact"].upper()!="HIGH":
                raise ValueError("Calendar entries must be USD HIGH impact")
            if urlsplit(r["source_url"]).hostname not in OFFICIAL:
                raise ValueError("Unverified macro calendar host: "+r["source_url"])
            local=datetime.fromisoformat(r["event_time_et"])
            if local.tzinfo is not None:raise ValueError("event_time_et must be NY-local without offset")
            eastern=local.replace(tzinfo=ZoneInfo("America/New_York"))
            # Round-trip catches non-existent DST transition times in source.
            back=eastern.astimezone(timezone.utc).astimezone(ZoneInfo("America/New_York")).replace(tzinfo=None)
            if back!=local:raise ValueError("Invalid DST local time")
            events.append((int(eastern.timestamp()*1000),r))
        if len({t for t,r in events})!=len(events):
            raise ValueError("Duplicate event times; de-duplicate before use")
        self.events=sorted(events)
        self.source=str(path)
        self.completeness="SELECTED_CORE_USD_MACRO_ONLY"
    def blocked(self,msc,pre=60,post=30):
        for t,r in self.events:
            if t-pre*60000<=msc<=t+post*60000:return True
        return False
    def describe(self):
        return [{"utc":datetime.fromtimestamp(t/1000,timezone.utc).isoformat(),
                 "category":r["category"],"source_url":r["source_url"]} for t,r in self.events]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--csv",required=True)
    p.add_argument("--require-exhaustive",action="store_true")
    p.add_argument("--report",required=True)
    args=p.parse_args()
    news=USDNews(args.csv)
    status="PARTIAL_USD_MACRO_BLACKOUT_NOT_FULL_HIGH_IMPACT"
    payload={"status":status,"completeness":news.completeness,
        "event_count":len(news.events),"events":news.describe(),
        "policy":"Block entries 60 min before / 30 min after scheduled release. No silent fallback."}
    Path(args.report).write_text(json.dumps(payload,indent=2),encoding="utf-8")
    print(json.dumps({"status":status,"events":len(news.events)},indent=2))
    if args.require_exhaustive:
        raise SystemExit("EXHAUSTIVE_NEWS_REQUIREMENT_UNMET: core events only")
if __name__=="__main__":main()
