#!/usr/bin/env python3
"""P0 full-month training-only observed tick coverage and immutable checksum.

Stream March 2024 quote CSV, require >15 populated trading days, no fabricated
ticks and produce MT5 historical import CSV. Market holidays not filled.
"""
from __future__ import annotations
import argparse,csv,hashlib,json,math
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path

def run(source:Path,output:Path,mt5_csv:Path):
    month_start=int(datetime(2024,3,1,tzinfo=timezone.utc).timestamp()*1000)
    month_end=int(datetime(2024,4,1,tzinfo=timezone.utc).timestamp()*1000)
    h=hashlib.sha256()
    ticks=0;prev=-1;first=None;last=None;same_ms=0
    days=Counter();hours=Counter();minutes=Counter()
    spread_reservoir=[]
    output.parent.mkdir(parents=True,exist_ok=True)
    mt5_csv.parent.mkdir(parents=True,exist_ok=True)
    with source.open("rb") as inp,mt5_csv.open("w",encoding="ascii",newline="") as out:
        head=inp.readline();h.update(head)
        columns=next(csv.reader([head.decode("utf-8-sig")]))
        expected={"timestamp","askPrice","bidPrice"}
        if not expected.issubset(columns):raise ValueError(f"Missing tick fields {expected-set(columns)}")
        inds={k:columns.index(k) for k in expected}
        writer=csv.writer(out,lineterminator="\n")
        writer.writerow(["time_msc","bid","ask"])
        for line in inp:
            h.update(line)
            row=next(csv.reader([line.decode("utf-8-sig")]))
            ms=int(row[inds["timestamp"]])
            ask=float(row[inds["askPrice"]]);bid=float(row[inds["bidPrice"]])
            if not month_start<=ms<month_end or ms<prev or bid<=0 or ask<bid or not(math.isfinite(bid) and math.isfinite(ask)):
                raise ValueError(f"Invalid Dukascopy market tick chronology {ticks}")
            if ms==prev:same_ms+=1
            day=(ms-month_start)//86400000
            days[day]+=1;hours[(ms-month_start)//3600000]+=1;minutes[(ms-month_start)//60000]+=1
            if ticks%200==0:spread_reservoir.append(ask-bid)
            if first is None:first=ms
            last=prev=ms
            ticks+=1
            writer.writerow((ms,f"{bid:.5f}",f"{ask:.5f}"))
    if ticks<1000000 or len(days)<15:
        raise ValueError(f"Insufficient March tick sample: {ticks} ticks {len(days)} active days")
    if any(v<1000 for d,v in days.items() if d not in (0,)): # very short open/closed market days must be reviewed
        raise ValueError("Unexpected sparse active source day")
    spread_reservoir.sort()
    def p(q):
        rank=(len(spread_reservoir)-1)*q;i=int(rank);frac=rank-i
        return round(spread_reservoir[i]*(1-frac)+spread_reservoir[min(i+1,len(spread_reservoir)-1)]*frac,5)
    report={"status":"month_source_ticks_verified","month_utc":"2024-03",
       "raw_sha256":h.hexdigest(),
       "mt5_csv_sha256":hashlib.sha256(mt5_csv.read_bytes()).hexdigest(),
       "original_raw_bytes":source.stat().st_size,
       "ticks":ticks,"first_ms":first,"last_ms":last,
       "active_days":len(days),
       "count_by_day_utc":{f"2024-03-{day+1:02d}":count for day,count in sorted(days.items())},
       "minutes_with_observed_ticks":len(minutes),
       "duplicate_same_millisecond_timestamp_rows":same_ms,
       "spread_sampled_every_200_ticks":{"sample_size":len(spread_reservoir),
          "median":p(.5),"p90":p(.9),"p95":p(.95),"p99":p(.99)},
       "observed_bid_ask":True,"synthetic_ticks":False,
       "complete_calendar_month_for_market_activity":False,
       "broker_quote_equivalence":False,"training_only":True,
       "note":"Holiday, market closures and upstream outages are not filled. Day counts are observed, not guaranteed 100% coverage."}
    output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(f"DUKA_P0_MONTH_VALIDATED month=2024-03 ticks={ticks} active_days={len(days)} SHA256={report['raw_sha256']}")
    return report
if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("--input",type=Path,required=True)
    a.add_argument("--output",type=Path,required=True)
    a.add_argument("--mt5-csv",type=Path,required=True)
    p=a.parse_args();run(p.input,p.output,p.mt5_csv)
