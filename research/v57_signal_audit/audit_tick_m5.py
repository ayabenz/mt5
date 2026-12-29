#!/usr/bin/env python3
"""Rebuild closed M5 BID OHLC from captured ticks, separating market inactivity from signal misses.
This is a bar-data integrity tool, NOT a V5.7 strategy signal replay.
"""
import argparse,csv,json,datetime
from collections import Counter
from pathlib import Path
def replay(path):
    prev=-1
    bar_open=None
    first=None
    last=None
    hi=None;lo=None
    ticks=0;bars=0;gaps=0;gap_minutes=0
    sample=[]
    month_counts=Counter()
    def close_bar():
        nonlocal bars
        if bar_open is None:return
        bars+=1
        month=datetime.datetime.fromtimestamp(bar_open,datetime.timezone.utc).strftime("%Y-%m")
        month_counts[month]+=1
    with open(path,encoding="utf-8-sig",newline="") as f:
        rd=csv.DictReader(f)
        if not {"time_msc","bid","ask"}.issubset(rd.fieldnames or []):
            raise ValueError("Tick capture schema mismatch")
        for row in rd:
            msc=int(row["time_msc"])
            bid=float(row["bid"]);ask=float(row["ask"])
            if msc<prev or msc<=0 or bid<=0 or ask<bid:
                raise ValueError("Out-of-order or invalid tick")
            prev=msc;ticks+=1
            bucket=((msc//1000)//300)*300
            if bar_open is None:
                bar_open=bucket;first=last=hi=lo=bid;continue
            if bucket!=bar_open:
                if bucket<bar_open:raise ValueError("Tick bar order reversal")
                close_bar()
                n=(bucket-bar_open)//300
                if n>1:
                    gaps+=1;gap_minutes+=(n-1)*5
                    if len(sample)<30:
                        sample.append({"after":datetime.datetime.fromtimestamp(bar_open,datetime.timezone.utc).isoformat(),
                                       "next":datetime.datetime.fromtimestamp(bucket,datetime.timezone.utc).isoformat(),
                                       "absent_m5_minutes":(n-1)*5})
                bar_open=bucket;first=last=hi=lo=bid
            else:
                hi=max(hi,bid);lo=min(lo,bid);last=bid
    close_bar()
    if ticks==0:raise ValueError("Empty tick capture")
    return {"status":"CLOSED_M5_TICK_BAR_INTEGRITY_ONLY",
        "ticks":ticks,"nonempty_m5_bars":bars,"gaps_between_consecutive_nonempty_bars":gaps,
        "empty_m5_minutes":gap_minutes,"monthly_nonempty_m5_bars":dict(month_counts),
        "gap_examples":sample,
        "warning":"Empty bars can reflect market closures; this tool does not reconstruct V5.7 signals or establish all missed indicator calls"}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--ticks",required=True)
    p.add_argument("--report",required=True)
    a=p.parse_args()
    output=replay(a.ticks)
    Path(a.report).write_text(json.dumps(output,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in output.items() if k!="gap_examples"},indent=2))
