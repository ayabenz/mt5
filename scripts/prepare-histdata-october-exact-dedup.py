#!/usr/bin/env python3
"""Lossless-quote HistData October repeated-hour deduplication for MT5 staging.

The three original 2023-2025 October archives contain precisely replayed
last-Sunday 19:00-19:59 source-clock hour; retain first stream, discard only
byte-for-byte identical replay. Preserve all other input rows in source order.
Fix timestamp interpretation only by the pre-existing documented fixed EST +5h
mapping. Never edit original ZIP. Fail on ANY non-identical duplicate.
"""
import argparse
import csv
import datetime as dt
import gzip
import hashlib
import json
import re
import zipfile
from pathlib import Path

VALID_MONTHS={"202310","202410","202510"}
ROW=re.compile(rb"^(\d{8}) (\d{9}),(\d+(?:\.\d+)?),(\d+(?:\.\d+)?),(\d+(?:\.\d+)?)$")
UTC_OFFSET=dt.timedelta(hours=5)
MAX_HOUR_TICKS=250000

def sha256(path):
    h=hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda:stream.read(1<<20),b""):
            h.update(block)
    return h.hexdigest()

def convert(archive,manifest,month,output,report):
    if month not in VALID_MONTHS:raise ValueError("Only October 2023, 2024, 2025 supported")
    m=json.loads(manifest.read_text(encoding="utf-8-sig"))
    if m.get("month")!=month or m.get("sha256")!=sha256(archive):
        raise ValueError("Original source month or SHA256 invalid")
    output.parent.mkdir(parents=True,exist_ok=True)
    first_hour=[]
    replay_started=False
    replay_finished=False
    count_replayed=0
    rewind_prev=None
    rewind_current=None
    src_previous=None
    kept_previous=None
    source_rows=kept_rows=0
    first_utc=last_utc=None
    with zipfile.ZipFile(archive) as z:
        members=[a for a in z.infolist() if a.filename.lower().endswith(".csv")]
        if len(members)!=1:raise ValueError("Expected exactly one source CSV member")
        with z.open(members[0]) as source,gzip.open(output,"wt",encoding="utf-8",newline="") as target:
            writer=csv.writer(target)
            writer.writerow(["utc_timestamp_msc","bid","ask","source_volume"])
            for raw in source:
                raw=raw.strip()
                if not raw:continue
                source_rows+=1
                x=ROW.fullmatch(raw)
                if not x:raise ValueError(f"Malformed original CSV row {source_rows}")
                date,clock,bid,ask,vol=x.groups()
                if date.decode()[:6]!=month:raise ValueError("Source ZIP has tick outside month")
                ts=dt.datetime.strptime((date+clock).decode(),"%Y%m%d%H%M%S%f")
                if not 0<float(bid)<=float(ask):
                    raise ValueError(f"Invalid source prices at row {source_rows}")
                in_hour=(ts.month==10 and ts.weekday()==6 and ts.day>=25 and ts.hour==19)
                if src_previous is not None and ts<src_previous:
                    if replay_started or not first_hour or not in_hour or not (
                        src_previous.date()==ts.date() and src_previous.hour==19
                        and src_previous.minute==59 and ts.minute==0
                        and 3500<=(src_previous-ts).total_seconds()<=3600
                    ):
                        raise ValueError(f"Unexpected additional/out-of-policy rollback at row {source_rows}")
                    replay_started=True
                    rewind_prev=src_previous.isoformat(timespec="milliseconds")
                    rewind_current=ts.isoformat(timespec="milliseconds")
                if replay_started and not replay_finished:
                    if in_hour:
                        if count_replayed>=len(first_hour) or first_hour[count_replayed]!=raw:
                            raise ValueError(f"Repeated hour is NOT identical at row {source_rows}; reject")
                        count_replayed+=1
                        src_previous=ts
                        continue
                    if count_replayed!=len(first_hour):
                        raise ValueError(f"Repeated hour differs in length: original={len(first_hour)}, replay={count_replayed}")
                    replay_finished=True
                elif in_hour:
                    if len(first_hour)>=MAX_HOUR_TICKS:raise ValueError("Hour replay sample exceeds memory guard")
                    first_hour.append(raw)
                utc=ts+UTC_OFFSET
                if kept_previous is not None and utc<kept_previous:
                    raise ValueError(f"Retained output chronology regressed at row {source_rows}")
                utc_text=utc.strftime("%Y.%m.%d %H:%M:%S.%f")[:23]
                writer.writerow([utc_text,bid.decode(),ask.decode(),vol.decode()])
                kept_rows+=1
                first_utc=first_utc or utc_text
                last_utc=utc_text
                kept_previous=utc
                src_previous=ts
    if not replay_started or not replay_finished or not first_hour or count_replayed!=len(first_hour):
        raise ValueError("Expected exactly one fully byte-identical October replay hour")
    if kept_rows+count_replayed!=source_rows:
        raise ValueError("Internal source vs retained tick count mismatch")
    result={
        "month":month,"source_month":month,"ticks":kept_rows,"symbol":"XAUUSD_HISTDATA",
        "status":"verified_exact_duplicate_hour_removed_not_imported",
        "source_zip_sha256":m["sha256"],
        "source_tick_rows":source_rows,
        "retained_tick_rows":kept_rows,
        "discarded_exact_duplicate_rows":count_replayed,
        "repeated_hour_first_block_rows":len(first_hour),
        "exact_match_fraction":1.0,
        "clock_before_rewind":rewind_prev,"clock_after_rewind":rewind_current,
        "utc_offset_hours":5,
        "source_order_of_retained_ticks_preserved":True,
        "retained_bid_ask_volume_unchanged":True,
        "original_zip_modified":False,
        "timestamp_correction_mode":"exact_duplicate_hour_removed",
        "timestamp_corrected_rows":0,
        "maximum_timestamp_adjustment_ms":0,
        "output_sha256":sha256(output),
        "output_bytes":output.stat().st_size,
        "first_utc":first_utc,"last_utc":last_utc,
        "imported_to_mt5":False,
        "independent_timezone_reference_verified":False,
        "interpretation":"An identical hour was replayed twice in source; retain the first copy and drop the identical second copy.",
    }
    report.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(f"EXACT_HOUR_DEDUP_SUCCESS month={month} source_rows={source_rows} "
          f"retained={kept_rows} duplicates={count_replayed} first={first_utc} last={last_utc}")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--zip",type=Path,required=True)
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--month",required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    convert(a.zip,a.manifest,a.month,a.output,a.report)
