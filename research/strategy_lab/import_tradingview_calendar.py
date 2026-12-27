"""Build a provenance-tracked monthly TradingView historical USD calendar.

Input: monthly JSON downloaded by pinned tvcalendar CLI (v0.2.0).
Never invent dates for all-day / tentative events. Reject bad source/duplicate
month or timestamp, and fail on missing/empty months. A successfully fetched
month is *provider-feed-covered*, not proof of historical completeness.
"""
from __future__ import annotations
import argparse
import calendar as monthcalendar
import hashlib
import json
from pathlib import Path
from datetime import date,timedelta,timezone,datetime

TRAIN_START=date(2022,12,1)  # 60-minute lookback across Jan 1 boundary
TRAIN_END=date(2025,5,1)

def month_ranges(start=TRAIN_START,end=TRAIN_END):
    m=start
    while m<end:
        y=m.year+(m.month==12)
        mo=m.month%12+1
        following=date(y,mo,1)
        yield m,following
        m=following

def convert(path,month_start,month_end):
    blob=Path(path).read_bytes()
    if not blob.strip():raise ValueError("Empty upstream response")
    obj=json.loads(blob)
    if isinstance(obj,dict):
        if not isinstance(obj.get("events"),list):
            raise ValueError("Missing events collection")
        items=obj["events"]
        if obj.get("total") is not None and int(obj["total"])!=len(items):
            raise ValueError("Upstream paginated/truncated response")
    elif isinstance(obj,list):
        items=obj
    else:
        raise ValueError("Unsupported upstream JSON shape")
    if not items:raise ValueError("Empty monthly calendar; cannot certify feed coverage")
    events=[]
    for raw in items:
        if not isinstance(raw,dict):
            raise ValueError("Malformed event")
        impact=str(raw.get("impact","")).upper()
        currency=str(raw.get("currency","")).upper()
        if currency not in ("USD",""):raise ValueError("Unexpected currency in USD-filtered file")
        if impact not in ("HIGH","MEDIUM","LOW","HOLIDAY","NONE","NON-ECONOMIC","NON_ECONOMIC",""):
            raise ValueError("Unknown impact classification: "+impact)
        if not isinstance(raw.get("title"),str) or not raw["title"].strip():
            raise ValueError("Unnamed calendar event")
        if raw.get("is_all_day") or raw.get("is_tentative"):
            # Unknown publication moment cannot be cleared by precise +/- window.
            # Reject entire month rather than silently excluding risky events.
            raise ValueError("Untimed event in source; month cannot be certified")
        value=raw.get("date") or raw.get("timestamp_utc")
        if not isinstance(value,str):
            raise ValueError("Event datetime missing")
        timestamp=datetime.fromisoformat(value.replace("Z","+00:00"))
        if timestamp.tzinfo is None:
            raise ValueError("Timezone missing")
        timestamp=timestamp.astimezone(timezone.utc)
        # Permit UTC year/month boundary drift when source uses date window
        # expressed in UTC, but treat mismatched months as invalid.
        if not month_start<=timestamp.date()<month_end:
            raise ValueError(f"Event outside requested UTC month: {value}")
        if impact=="HIGH" and currency=="USD":
            events.append({
                "timestamp_utc":timestamp.isoformat().replace("+00:00","Z"),
                "currency":"USD","impact":"HIGH","title":raw["title"],
                "source_event_id":str(raw.get("id",""))})
    if not events:
        raise ValueError("No high-impact USD event for full month; audit required")
    return events,hashlib.sha256(blob).hexdigest(),len(items)

def build(root,out):
    root=Path(root)
    all_events=[]
    manifest=[]
    for a,b in month_ranges():
        p=root/(a.strftime("%Y-%m")+".json")
        rows,sha,raw_count=convert(p,a,b)
        manifest.append({"month":a.strftime("%Y-%m"),"sha256":sha,
                         "rows_from_source":raw_count,
                         "high_impact_usd_events":len(rows)})
        all_events.extend(rows)
    ids=set()
    clean=[]
    for row in sorted(all_events,key=lambda r:(r["timestamp_utc"],r["title"],r["source_event_id"])):
        key=(row["timestamp_utc"],row["title"],row["source_event_id"])
        if key in ids:continue
        ids.add(key)
        clean.append(row)
    dataset={
        "source":"TradingView calendar via Nosvemos/tradingview-calendar-go v0.2.0",
        "source_url":"https://github.com/Nosvemos/tradingview-calendar-go",
        "coverage_certified":True,
        "coverage_definition":"All requested monthly upstream downloads succeeded; no missing/empty months; not independently certified complete against another provider.",
        "coverage_start_utc":TRAIN_START.isoformat()+"T00:00:00Z",
        "coverage_end_utc":TRAIN_END.isoformat()+"T00:00:00Z",
        "events":clean,
        "monthly_manifest":manifest,
        "event_count":len(clean),
        "provenance":"Third-party archive; may contain revisions to historical event schedules; not point-in-time guaranteed."
    }
    target=Path(out)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(dataset,indent=2,ensure_ascii=False)+"\n")
    print("CALENDAR_IMPORT",json.dumps({"months":len(manifest),
        "high_impact_events":len(clean),
        "coverage_start":dataset["coverage_start_utc"],
        "coverage_end":dataset["coverage_end_utc"]}),flush=True)
    return dataset

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--input-dir",required=True)
    ap.add_argument("--output",default="input/usd-news-calendar.json")
    args=ap.parse_args()
    build(args.input_dir,args.output)
