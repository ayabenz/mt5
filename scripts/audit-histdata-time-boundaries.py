#!/usr/bin/env python3
"""Audit UTC assumptions across Sep/Oct/Nov HistData monthly ZIP boundaries.

Read-only metadata. Does not certify source timezone, rewrite quotes, or import MT5.
"""
import argparse
import datetime as dt
import hashlib
import json
import zipfile
from pathlib import Path

def sha256(path):
    h=hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1<<20),b""):
            h.update(block)
    return h.hexdigest()

def parse(raw):
    field=raw.strip().decode("ascii").split(",")[0]
    return dt.datetime.strptime(field,"%Y%m%d %H%M%S%f")

def bounds(archive, manifest, month):
    info=json.loads(manifest.read_text("utf-8"))
    if info["month"]!=month or sha256(archive)!=info["sha256"]:
        raise ValueError("Source SHA256/month mismatch: "+month)
    first=last=None
    rows=0
    with zipfile.ZipFile(archive) as z:
        names=[n for n in z.namelist() if n.endswith(".csv")]
        if len(names)!=1:raise ValueError("Invalid source member list")
        with z.open(names[0]) as stream:
            for raw in stream:
                if raw.strip():
                    row=parse(raw)
                    if first is None:first=row
                    last=row
                    rows+=1
    if not rows or first.strftime("%Y%m")!=month or last.strftime("%Y%m")!=month:
        raise ValueError("No valid rows or wrong source date: "+month)
    return {"source_rows":rows,"source_first":first.isoformat(timespec="milliseconds"),
            "source_last":last.isoformat(timespec="milliseconds"),
            "first_dt":first,"last_dt":last}

def main(root,year,out):
    months=[f"{year}09",f"{year}10",f"{year}11"]
    raw={}
    for month in months:
        raw[month]=bounds(root/f"{month}.zip",root/f"{month}.json",month)
    october_normalized=json.loads((root/"october-normalized.json").read_text("utf-8"))
    if october_normalized.get("source_month")!=months[1] or len(october_normalized.get("observed_clock_rollbacks",[]))!=1:
        raise ValueError("October corrected manifest missing exactly one rollback")
    original_oct=json.loads((root/f"{months[1]}.json").read_text("utf-8"))
    if original_oct.get("sha256")!=october_normalized.get("source_zip_sha256"):
        raise ValueError("October normalizer does not match downloaded source")
    norm_start=dt.datetime.strptime(october_normalized["first_utc"],"%Y.%m.%d %H:%M:%S.%f")
    norm_end=dt.datetime.strptime(october_normalized["last_utc"],"%Y.%m.%d %H:%M:%S.%f")
    candidates={
        "published_fixed_EST_plus_5":(raw[months[1]]["first_dt"]+dt.timedelta(hours=5),raw[months[1]]["last_dt"]+dt.timedelta(hours=5)),
        "provisional_october_4_then_5":(norm_start,norm_end),
    }
    before=raw[months[0]]["last_dt"]+dt.timedelta(hours=5)
    after=raw[months[2]]["first_dt"]+dt.timedelta(hours=5)
    strategies={}
    for name,(first,last) in candidates.items():
        left=(first-before).total_seconds()
        right=(after-last).total_seconds()
        strategies[name]={
            "previous_month_last_utc_assumed":before.isoformat(timespec="milliseconds"),
            "october_first_utc":first.isoformat(timespec="milliseconds"),
            "october_last_utc":last.isoformat(timespec="milliseconds"),
            "next_month_first_utc_assumed":after.isoformat(timespec="milliseconds"),
            "gap_prev_to_oct_seconds":left,
            "gap_oct_to_next_seconds":right,
            "cross_month_overlap":left<0 or right<0,
        }
    result={
       "year":year,"symbol":"XAUUSD",
       "source":"HistData.com",
       "months":{m:{k:v for k,v in raw[m].items() if not k.endswith("_dt")} for m in months},
       "october_rollback":october_normalized["observed_clock_rollbacks"][0],
       "strategies":strategies,
       "provider_documentation_timezone":"EST fixed UTC-05 without daylight saving",
       "timezone_verified_independently":False,
       "approved_for_mt5_import":False,
       "assessment":"Cross-month nonoverlap is necessary but not sufficient. Need provider/source-session confirmation of +4/+5 seasonal mapping; raw source retained.",
    }
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print("Boundary audit",year,[(k,int(v["gap_prev_to_oct_seconds"]),int(v["gap_oct_to_next_seconds"]),v["cross_month_overlap"]) for k,v in strategies.items()])
    if any(x["cross_month_overlap"] for x in strategies.values()):
        raise RuntimeError("Cross-month tick overlap detected; review required")

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("--root",required=True,type=Path)
    a.add_argument("--year",required=True,type=int,choices=[2023,2024,2025])
    a.add_argument("--output",required=True,type=Path)
    x=a.parse_args()
    main(x.root,x.year,x.output)
