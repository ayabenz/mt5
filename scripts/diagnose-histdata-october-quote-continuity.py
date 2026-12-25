#!/usr/bin/env python3
"""Diagnose Oct clock-hour rewind around market reopening, quote discontinuities.

Never edits source ZIP or native MT5 history. Reports whether the two repeated
hour blocks look like identical replay, independent quote streams or disorder.
"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import zipfile
from collections import Counter

def stream(archive, manifest, month):
    m=json.loads(manifest.read_text("utf-8"))
    hasher=hashlib.sha256()
    with archive.open("rb") as f:
        for b in iter(lambda: f.read(1<<20),b""):hasher.update(b)
    if hasher.hexdigest()!=m["sha256"] or m["month"]!=month:
        raise ValueError("Source ZIP manifest mismatch")
    with zipfile.ZipFile(archive) as z:
        members=[i for i in z.infolist() if i.filename.lower().endswith(".csv")]
        if len(members)!=1:raise ValueError("Expected one CSV")
        with z.open(members[0]) as source:
            for row,line in enumerate(source,1):
                if not line.strip():continue
                p=line.strip().decode("ascii").split(",")
                if len(p)!=4:raise ValueError("Invalid row fields")
                ts=dt.datetime.strptime(p[0],"%Y%m%d %H%M%S%f")
                if ts.strftime("%Y%m")!=month:raise ValueError("Out of month")
                yield row,ts,p[1],p[2]

def diagnose(archive,manifest,month,out):
    prev=None
    backwards=[]
    prev_quote=None
    rewind_before=None
    rewind_after=None
    blocks=[[],[]]
    blockid=0
    block_start=None
    block_price_jumps=[]
    # Collect only the 19h Sunday fallback-hour quote records;
    # logging is capped so the audit remains memory bounded.
    total_rows=0
    for row,ts,bid,ask in stream(archive,manifest,month):
        total_rows+=1
        if prev and ts<prev:
            delta=(prev-ts).total_seconds()
            backwards.append({"row":row,"before":prev.isoformat(timespec="milliseconds"),
                              "after":ts.isoformat(timespec="milliseconds"),
                              "rollback_seconds":delta,
                              "bid_previous":prev_quote[0],"ask_previous":prev_quote[1],
                              "bid_current":bid,"ask_current":ask,
                              "mid_price_jump":round((float(bid)+float(ask)-float(prev_quote[0])-float(prev_quote[1]))/2,5)})
            if len(backwards)==1:
                blockid=1
                rewind_before=prev
                rewind_after=ts
        if ts.month==10 and ts.weekday()==6 and ts.day>=25 and ts.hour==19:
            if len(blocks[blockid])<250000:
                blocks[blockid].append((ts.strftime("%H%M%S%f"),bid,ask))
        prev=ts
        prev_quote=(bid,ask)
    unique_quote_sets=[Counter(x) for x in blocks]
    common=sum((unique_quote_sets[0]&unique_quote_sets[1]).values())
    initial=[len(x) for x in blocks]
    r={
        "month":month,
        "source_rows":total_rows,
        "rollback_count":len(backwards),
        "rollbacks":backwards[:4],
        "two_repeated_sunday_19h_segments_sampled_rows":initial,
        "exact_duplicate_timestamp_bid_ask_rows_across_segments":common,
        "exact_duplicate_fraction_of_smaller_segment":round(common/min(initial),6) if min(initial) else None,
        "samples_before":blocks[0][:4],
        "samples_after":blocks[1][:4],
        "provider_timezone_certified":False,
        "automatically_importable":False,
        "source_modified":False,
    }
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(r,indent=2))
    print("CLOCK_HOUR_DIAG",json.dumps({k:r[k] for k in ("month","source_rows","rollback_count","rollbacks","two_repeated_sunday_19h_segments_sampled_rows","exact_duplicate_fraction_of_smaller_segment")}))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--zip",type=Path,required=True)
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--month",required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    diagnose(a.zip,a.manifest,a.month,a.output)
