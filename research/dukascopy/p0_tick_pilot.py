#!/usr/bin/env python3
"""Audit one immutable Dukascopy UTC training day and emit MT5 import CSV.
No strategy optimization or broker fill inference. Source is raw bid/ask ticks.
"""
import argparse,csv,hashlib,json,math,statistics
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path

def audit(source,output,mt5csv,day):
    h=hashlib.sha256()
    hours=Counter()
    per_min=Counter()
    spread=[]
    count=0
    duplicates=0
    same_ms=0
    negative=0
    prev_ms=-1
    first=last=None
    base=int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()*1000)
    limit=base+86400000
    output.parent.mkdir(parents=True,exist_ok=True)
    mt5csv.parent.mkdir(parents=True,exist_ok=True)
    with source.open("rb") as fd,mt5csv.open("w",newline="",encoding="ascii") as out:
        header=fd.readline();h.update(header)
        cols=next(csv.reader([header.decode("utf-8-sig")]))
        if not {"timestamp","askPrice","bidPrice"}.issubset(cols):
            raise ValueError("Unexpected raw tick CSV columns")
        j={k:cols.index(k) for k in ("timestamp","askPrice","bidPrice")}
        writer=csv.writer(out,lineterminator="\n")
        writer.writerow(["time_msc","bid","ask"])
        for line in fd:
            h.update(line)
            v=next(csv.reader([line.decode("utf-8-sig")]))
            ms=int(v[j["timestamp"]])
            bid=float(v[j["bidPrice"]]);ask=float(v[j["askPrice"]])
            if ms<base or ms>=limit or ms<prev_ms or not math.isfinite(bid) or not math.isfinite(ask) or bid<=0 or ask<bid:
                raise ValueError(f"Invalid tick chronology/quote at record {count+1}")
            if ms==prev_ms:same_ms+=1
            if count and ms-prev_ms>60000:negative+=1
            prev_ms=ms
            first=ms if first is None else first
            last=ms
            spr=ask-bid
            spread.append(spr)
            hours[(ms-base)//3600000]+=1
            per_min[(ms-base)//60000]+=1
            writer.writerow([ms,f"{bid:.5f}",f"{ask:.5f}"])
            count+=1
    if count<1000:raise ValueError("Too few source ticks for one-day pilot")
    spread.sort()
    def pct(p):
        rank=(len(spread)-1)*p
        i=int(rank);frac=rank-i
        return round(spread[i]+frac*(spread[min(i+1,len(spread)-1)]-spread[i]),6)
    minutes=len(per_min)
    result={"schema_version":1,"source":"dukascopy-node@1.52.0 original bid/ask tick CSV",
      "day_utc":day,"source_sha256":h.hexdigest(),"mt5_csv_sha256":hashlib.sha256(mt5csv.read_bytes()).hexdigest(),"tick_count":count,
      "first_time_msc":first,"last_time_msc":last,
      "raw_byte_count":source.stat().st_size,
      "duplicate_millisecond_timestamps":same_ms,
      "large_gt60s_gaps":negative,
      "nonempty_minutes":minutes,
      "utc_hour_tick_counts":{f"{hour:02d}":hours.get(hour,0) for hour in range(24)},
      "spread_usd_per_ounce":{"median":pct(.5),"p90":pct(.9),"p95":pct(.95),"p99":pct(.99),
                               "min":round(spread[0],6),"max":round(spread[-1],6)},
      "synthetic_tick_generation":False,
      "observed_quote_provenance":True,
      "full_month_coverage_verified":False,
      "import_input_only":True,
      "future_untouched_holdout":False}
    output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(f"DUKA_P0_REAL_QUOTES_VERIFIED day={day} ticks={count} nonempty_minutes={minutes} sha256={h.hexdigest()}")
    return result
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--mt5-csv",type=Path,required=True)
    p.add_argument("--day",default="2024-03-05")
    a=p.parse_args()
    audit(a.input,a.output,a.mt5_csv,a.day)
if __name__=="__main__":main()
