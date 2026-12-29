#!/usr/bin/env python3
"""Validate historical USD MetaQuotes CALENDAR_IMPORTANCE_HIGH archive against BLS/Fed/BEA anchors.
Fail closed if any source byte, count, UTC assumption, or DST anchor changes.
Month-specific verification only: March 2025.
"""
import argparse,csv,datetime,hashlib,json
from pathlib import Path
from zoneinfo import ZoneInfo
EXPECTED_SHA="6b93e3e26d08f25a729a1cd332a8f15231eff69160d7fd87a50d2268dd95269a"
ANCHORS={
 "Nonfarm Payrolls":"2025.03.07 13:30:00",
 "JOLTS Job Openings":"2025.03.11 14:00:00",
 "CPI m/m":"2025.03.12 12:30:00",
 "PPI m/m":"2025.03.13 12:30:00",
 "Fed Interest Rate Decision":"2025.03.19 18:00:00",
 "GDP q/q":"2025.03.27 12:30:00",
 "Core PCE Price Index m/m":"2025.03.28 12:30:00"
}
def normalize(src,status,out,report):
    raw=Path(src).read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    if digest!=EXPECTED_SHA:
        raise ValueError("Unpinned calendar source data; manual audit required before use: "+digest)
    with open(src,encoding="utf-8-sig",newline="") as f:rows=list(csv.DictReader(f))
    with open(status,encoding="utf-8-sig",newline="") as f:statusrows=list(csv.DictReader(f))
    if len(statusrows)!=1 or statusrows[0]["status"]!="SERVER_TIME_ARCHIVE_CREATED_NEEDS_HISTORICAL_DST_CONVERSION":
        raise ValueError("Calendar exporter did not provide valid source status")
    meta=statusrows[0]
    if len(rows)!=42 or int(meta["result_count"])!=299 or int(meta["high_count"])!=42:
        raise ValueError("Calendar event count does not match March 2025 pinned source")
    if int(meta["offset_seconds_now"])!=0 or any(int(x["offset_now_seconds"])!=0 for x in rows):
        raise ValueError("Nonzero broker offset; historical GMT assumption not validated")
    seen={r["title"]:r["event_time_server"] for r in rows}
    for name,instant in ANCHORS.items():
        if seen.get(name)!=instant:
            raise ValueError("Failed authoritative US release timezone/DST anchor "+name)
    output=[]
    ids=set()
    for e in rows:
        if (e["event_id"],e["event_time_server"]) in ids:raise ValueError("Duplicate historical event")
        ids.add((e["event_id"],e["event_time_server"]))
        if e["currency"]!="USD" or e["importance"]!="3":
            raise ValueError("Archive includes non-USD or nonhigh event")
        dt=datetime.datetime.strptime(e["event_time_server"],"%Y.%m.%d %H:%M:%S").replace(tzinfo=datetime.timezone.utc)
        if not (datetime.datetime(2025,3,1,tzinfo=datetime.timezone.utc)<=dt<datetime.datetime(2025,4,1,tzinfo=datetime.timezone.utc)):
            raise ValueError("Out-of-window calendar event")
        et=dt.astimezone(ZoneInfo("America/New_York")).replace(tzinfo=None)
        output.append({"event_time_et":et.isoformat(),"currency":"USD","category":e["title"],"impact":"HIGH",
                       "title":e["title"],"source_url":"https://www.mql5.com/en/docs/calendar"})
    with open(out,"w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=["event_time_et","currency","category","impact","title","source_url"])
        writer.writeheader();writer.writerows(output)
    norm_sha=hashlib.sha256(Path(out).read_bytes()).hexdigest()
    proof={"status":"VERIFIED_MT5_USD_HIGH_MARCH2025",
       "source_run_id":52447139325,"raw_source_sha256":digest,
       "normalized_sha256":norm_sha,"mt5_calendar_values":299,
       "high_events":len(output),"matched_official_utc_anchors":len(ANCHORS),
       "calendar_coverage_start_utc":"2025-03-01T00:00:00Z",
       "calendar_coverage_end_utc":"2025-04-01T00:00:00Z",
       "coverage":"ALL_MT5_CALENDAR_IMPORTANCE_HIGH_USD_IN_ARCHIVED_MONTH",
       "limitation":"High impact per MetaQuotes calendar classification, not an independently exhaustive universe of all USD macro releases."}
    Path(report).write_text(json.dumps(proof,indent=2),encoding="utf-8")
    return proof
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--raw",required=True);p.add_argument("--status",required=True)
    p.add_argument("--out",required=True);p.add_argument("--report",required=True)
    a=p.parse_args();print(json.dumps(normalize(a.raw,a.status,a.out,a.report),indent=2))
