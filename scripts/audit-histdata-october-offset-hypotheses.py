#!/usr/bin/env python3
"""Compare explicit October clock-overlap timezone hypotheses with adjacent source months.

Read-only; no candidate is automatically approved. Considers raw chronological
order across all observations, including the autumn backward-clock transition.
"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import zipfile

def sha256(path):
    h=hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1<<20),b""):
            h.update(chunk)
    return h.hexdigest()

def month_source(folder, month, october=False):
    manifest=json.loads((folder/f"{month}.json").read_text("utf-8"))
    archive=folder/f"{month}.zip"
    if manifest.get("month")!=month or sha256(archive)!=manifest.get("sha256"):
        raise ValueError(f"Original HistData {month} ZIP checksum mismatch")
    first=last=None
    pre_transition=None
    transition_prev=transition_after=None
    row_count=0
    regressions=0
    with zipfile.ZipFile(archive) as z:
        members=[x for x in z.namelist() if x.lower().endswith(".csv")]
        if len(members)!=1:raise ValueError(f"{month}: unexpected ZIP CSV member count")
        with z.open(members[0]) as f:
            for line in f:
                if not line.strip():continue
                stamp=line.split(b",",1)[0].decode("ascii")
                timestamp=dt.datetime.strptime(stamp,"%Y%m%d %H%M%S%f")
                if timestamp.strftime("%Y%m") != month:
                    raise ValueError(f"{month}: row outside requested month")
                row_count+=1
                if last is not None and timestamp<last:
                    regressions+=1
                    if not october or regressions>1:
                        raise ValueError(f"{month}: unexpected regression count {regressions}")
                    transition_prev=last
                    transition_after=timestamp
                    pre_transition=row_count
                first=first or timestamp
                last=timestamp
    if not row_count:raise ValueError(f"{month} has no ticks")
    if october and regressions !=1:
        raise ValueError("Expected one October clock regression")
    return {"month":month,"rows":row_count,"first":first,"last":last,
            "transition_prev":transition_prev,"transition_after":transition_after,
            "transition_row":pre_transition}

def stamp(value):
    return value.isoformat(timespec="milliseconds")

def evaluate(folder,year,output):
    sep=month_source(folder,f"{year}09")
    octo=month_source(folder,f"{year}10",True)
    nov=month_source(folder,f"{year}11")
    transition=(octo["transition_prev"]-octo["transition_after"]).total_seconds()
    hypotheses=[]
    for before_offset in [4,5,6]:
        for after_offset in [4,5,6]:
            before=dt.timedelta(hours=before_offset)
            after=dt.timedelta(hours=after_offset)
            raw_jump=(octo["transition_after"]+after-octo["transition_prev"]-before).total_seconds()
            previous_gap=(octo["first"]+before-(sep["last"]+dt.timedelta(hours=5))).total_seconds()
            following_gap=(nov["first"]+dt.timedelta(hours=5)-(octo["last"]+after)).total_seconds()
            hypotheses.append({
                "before_utc_add_hours":before_offset,
                "after_utc_add_hours":after_offset,
                "transition_forward_seconds":raw_jump,
                "gap_sep_to_oct_seconds":previous_gap,
                "gap_oct_to_nov_seconds":following_gap,
                "internal_transition_monotonic":raw_jump>=0,
                "no_boundary_overlap":previous_gap>=0 and following_gap>=0,
                "structurally_plausible":raw_jump>=0 and previous_gap>=0 and following_gap>=0,
            })
    report={
        "year":year,
        "source":"HistData.com XAUUSD Generic ASCII Tick original archives",
        "reference_adjacent_month_offset_hours":5,
        "source_first_and_last":{
            "september_last":stamp(sep["last"]),
            "october_first":stamp(octo["first"]),
            "october_last":stamp(octo["last"]),
            "november_first":stamp(nov["first"]),
        },
        "october_transition":{
            "before":stamp(octo["transition_prev"]),
            "after":stamp(octo["transition_after"]),
            "rollback_seconds":transition,
            "row_number":octo["transition_row"],
        },
        "source_row_counts":{"september":sep["rows"],"october":octo["rows"],"november":nov["rows"]},
        "hypotheses":hypotheses,
        "plausible_hypotheses":[{"before":h["before_utc_add_hours"],"after":h["after_utc_add_hours"]}
                                 for h in hypotheses if h["structurally_plausible"]],
        "timezone_confirmed":False,
        "approved_for_native_mt5_import":False,
        "warning":"Passing nonoverlap is NOT timezone confirmation. A common +5h adjacent-month assumption can itself be incorrect.",
        "original_source_modified":False,
    }
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("OCTOBER_HYPOTHESES",year,"transition_rollback_seconds",transition)
    for row in hypotheses:
        print("OFFSET",row)
    print("PLAUDIBLE",report["plausible_hypotheses"])
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--year",type=int,required=True,choices=[2023,2024,2025])
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    evaluate(a.root,a.year,a.output)
