#!/usr/bin/env python3
"""Summarize HistData monthly backward-clock events; source never modified."""
import argparse,collections,datetime as dt,hashlib,json,zipfile
from pathlib import Path

def inspect(archive, manifest, month, output):
    m=json.loads(Path(manifest).read_text())
    sha=hashlib.sha256()
    with open(archive,"rb") as f:
        for c in iter(lambda:f.read(1024*1024),b""):sha.update(c)
    if sha.hexdigest()!=m["sha256"] or m["month"]!=month:raise RuntimeError("SHA256 mismatch")
    distributions=collections.Counter();examples=[];days=collections.Counter()
    prev=None;count=0;back=0;max_ms=0;overlap=0;min_negative=None
    with zipfile.ZipFile(archive) as z:
        members=[n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(members)!=1:raise RuntimeError("CSV count invalid")
        with z.open(members[0]) as f:
            for line in f:
                if not line.strip():continue
                fields=line.split(b",",1)
                ts=dt.datetime.strptime(fields[0].decode("ascii"),"%Y%m%d %H%M%S%f")
                count+=1
                if prev is not None and ts<prev:
                    diff=int((prev-ts).total_seconds()*1000+0.5)
                    back+=1
                    max_ms=max(max_ms,diff)
                    min_negative=diff if min_negative is None else min(min_negative,diff)
                    day=ts.strftime("%Y%m%d");days[day]+=1
                    bucket=("<=1ms" if diff<=1 else "<=10ms" if diff<=10 else "<=100ms" if diff<=100 else "<=1s" if diff<=1000 else "<=60s" if diff<=60000 else "<=1h" if diff<=3600000 else ">1h")
                    distributions[bucket]+=1
                    if len(examples)<12:examples.append({"row":count,"previous":prev.isoformat(timespec="milliseconds"),"current":ts.isoformat(timespec="milliseconds"),"rollback_ms":diff})
                prev=ts
    result={"month":month,"source_rows":count,"regressions":back,"max_rollback_ms":max_ms,"min_rollback_ms":min_negative,"buckets":dict(distributions),"regression_days":dict(days),"examples":examples,"source_sha256":m["sha256"],"source_modified":False}
    Path(output).write_text(json.dumps(result,indent=2))
    print("DIAGNOSTIC",month,"rows",count,"regressions",back,"max_rollback_ms",max_ms,"buckets",dict(distributions))
    for e in examples[:4]:print("EXAMPLE",month,e)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--zip",required=True)
    p.add_argument("--manifest",required=True)
    p.add_argument("--month",required=True)
    p.add_argument("--output",required=True)
    a=p.parse_args()
    inspect(a.zip,a.manifest,a.month,a.output)
