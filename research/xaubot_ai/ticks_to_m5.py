#!/usr/bin/env python3
"""Convert audited HISTDATA UTC bid/ask tick CSV.gz into closed M5 BID OHLCV.

Research only; preserves SHA256 provenance, no broker connection or orders.
Requires source sorted by UTC millisecond. Missing bars are NOT imputed.
"""
import argparse,csv,gzip,hashlib,json,math,calendar
from datetime import datetime,timezone,timedelta
from pathlib import Path

def digest(path):
 h=hashlib.sha256()
 with path.open("rb") as f:
  for b in iter(lambda:f.read(1048576),b""):h.update(b)
 return h.hexdigest()

def convert(path,out,report,expected_sha):
 actual=digest(path)
 if not expected_sha or actual.lower()!=expected_sha.lower():raise ValueError("Source SHA256 mismatch")
 out.parent.mkdir(parents=True,exist_ok=True);report.parent.mkdir(parents=True,exist_ok=True)
 total=0;bars=0;first=None;last=None;previous_ms=None
 gaps=0;gap_minutes=0
 with gzip.open(path,"rt",encoding="utf-8",newline="") as src,out.open("w",encoding="utf-8",newline="") as dst:
  reader=csv.DictReader(src)
  if reader.fieldnames!=["utc_timestamp_msc","bid","ask","source_volume"]:
   raise ValueError("Expected normalized HISTDATA UTC bid/ask schema")
  writer=csv.writer(dst)
  writer.writerow(["time","open","high","low","close","volume"])
  current=None;ohlc=None
  def emit():
   nonlocal bars,last
   if ohlc is None:return
   close_t=datetime.fromtimestamp((current+300000)/1000,tz=timezone.utc)
   writer.writerow([close_t.strftime("%Y-%m-%d %H:%M:%S"),
                    *[format(x,".5f") for x in ohlc[:4]],ohlc[4]])
   last=close_t.isoformat();bars+=1
  for row in reader:
   stamp=row["utc_timestamp_msc"]
   if stamp.isdecimal():
    ms=int(stamp)
   else:
    # Existing HistData normalizer writes "YYYY.MM.DD HH:MM:SS.mmm" UTC.
    # Parse explicitly rather than assuming machine-local timezone.
    d=datetime.strptime(stamp,"%Y.%m.%d %H:%M:%S.%f")
    if d.microsecond%1000!=0:raise ValueError("Sub-millisecond timestamp unsupported")
    ms=calendar.timegm(d.timetuple())*1000+d.microsecond//1000
   bid=float(row["bid"]);ask=float(row["ask"])
   if ms<0 or not(math.isfinite(bid) and math.isfinite(ask)) or bid<=0 or ask<bid:
    raise ValueError(f"Invalid bid/ask at tick {total+1}")
   if previous_ms is not None and ms<previous_ms:
    raise ValueError(f"Unsorted source ticks at {total+1}")
   bucket=(ms//300000)*300000
   if current is None:
    current=bucket;ohlc=[bid,bid,bid,bid,1]
    first=datetime.fromtimestamp(bucket/1000,tz=timezone.utc).isoformat()
   elif bucket!=current:
    if bucket<current:raise ValueError("Timestamp regression")
    delta=int((bucket-current)/60000)
    if delta>5:gaps+=1;gap_minutes+=delta-5
    emit()
    current=bucket;ohlc=[bid,bid,bid,bid,1]
   else:
    ohlc[1]=max(ohlc[1],bid);ohlc[2]=min(ohlc[2],bid)
    ohlc[3]=bid;ohlc[4]+=1
   total+=1;previous_ms=ms
  # Do not emit the most recent bucket: without a later tick we cannot
  # establish that its five-minute candle has closed.
 if total<2 or bars<2:raise ValueError("Insufficient source ticks/bars")
 result={"source_sha256":actual,"bars_sha256":digest(out),"source_ticks":total,
  "closed_m5_bid_bars":bars,"first_bar_open_utc":first,"last_bar_close_utc":last,
  "observed_gaps":gaps,"missing_five_minute_slots":gap_minutes//5,
  "bar_close_timestamp_utc":True,"trailing_unconfirmed_bar_dropped":1,"source":"HISTDATA_NORMALIZED_BID","orders_sent":0,
  "tick_execution_model_verified":False,"historical_news_tested":False}
 report.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n",encoding="utf-8")
 print("XAUBOT_HISTDATA_BARS",json.dumps(result,sort_keys=True))
 return result

def main():
 p=argparse.ArgumentParser()
 p.add_argument("--input",type=Path,required=True)
 p.add_argument("--expected-sha256",required=True)
 p.add_argument("--out",type=Path,required=True)
 p.add_argument("--report",type=Path,required=True)
 a=p.parse_args();convert(a.input,a.out,a.report,a.expected_sha256)
if __name__=="__main__":main()
