#!/usr/bin/env python3
"""Measure exact forward-only timestamp clamp required without editing any original tick."""
import argparse,datetime as dt,hashlib,json,zipfile,collections
from pathlib import Path

def main(zippath,manifest_path,month,out):
    meta=json.loads(manifest_path.read_text())
    h=hashlib.sha256()
    with zippath.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    assert meta["month"]==month and h.hexdigest()==meta["sha256"]
    count=0; adjusted=0; adjacent_regressions=0
    max_clamp_ms=0; max_adjacent_ms=0; max_streak=0; streak=0; at=[]
    prev_raw=None; prev_clamped=None
    bins=collections.Counter()
    with zipfile.ZipFile(zippath) as z:
        members=[n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(members)!=1:raise ValueError("Expected only one tick csv")
        with z.open(members[0]) as src:
            for line in src:
                if not line.strip():continue
                raw_ts=line.split(b",",1)[0].decode("ascii")
                raw=dt.datetime.strptime(raw_ts,"%Y%m%d %H%M%S%f")
                count+=1
                if prev_raw is not None and raw<prev_raw:
                    adjacent_regressions+=1
                    adj=int((prev_raw-raw).total_seconds()*1000)
                    max_adjacent_ms=max(max_adjacent_ms,adj)
                effective=raw if prev_clamped is None or raw>=prev_clamped else prev_clamped
                offset=int((effective-raw).total_seconds()*1000)
                if offset:
                    adjusted+=1; streak+=1;max_streak=max(max_streak,streak)
                    max_clamp_ms=max(max_clamp_ms,offset)
                    bins["<=1s" if offset<=1000 else "<=2s" if offset<=2000 else "<=5s" if offset<=5000 else ">5s"]+=1
                    if len(at)<8 and offset>1000:
                        at.append({"row":count,"raw":raw_ts,"corrected":effective.isoformat(timespec="milliseconds"),"shift_ms":offset})
                else:streak=0
                prev_raw=raw
                prev_clamped=effective
    result={
        "month":month,"source_sha256":meta["sha256"],"rows":count,
        "adjacent_regressions":adjacent_regressions,"max_adjacent_regression_ms":max_adjacent_ms,
        "rows_requiring_clamp":adjusted,"max_required_clamp_ms":max_clamp_ms,
        "maximum_consecutive_adjusted_rows":max_streak,"shift_buckets":dict(bins),
        "larger_shift_examples":at,"raw_source_modified":False,
        "safe_for_native_import":False,
    }
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2))
    print("MONOTONIC_DIAG",json.dumps(result))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--zip",type=Path,required=True)
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--month",required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    main(a.zip,a.manifest,a.month,a.output)
