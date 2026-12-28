#!/usr/bin/env python3
"""One-day historical XAUUSD quote audit. Compare at identical UTC minute stamps.
No synthetic quotes; HistData EST fixed UTC-5, Exness timestamps UTC.
Unavailability is reported explicitly, never replaced with Dukascopy values.
"""
import argparse,csv,hashlib,io,json,math,statistics,zipfile
from datetime import datetime,timezone,timedelta
from pathlib import Path
from collections import defaultdict

DAY="2026-09-15"
def number(s):
    x=float(s)
    if not math.isfinite(x):raise ValueError("nonfinite quote")
    return x
def parse_dt(s,kind):
    s=s.strip()
    if kind=="exness":
        dt=datetime.fromisoformat(s.replace("Z","+00:00"))
        if dt.tzinfo is None: dt=dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    if kind=="histdata":
        return datetime.strptime(s[:17],"%Y%m%d %H%M%S%f").replace(tzinfo=timezone(timedelta(hours=-5))).astimezone(timezone.utc)
    raise ValueError(kind)
def hash_file(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""):h.update(b)
    return h.hexdigest()
def audit(path,kind,out):
    out.parent.mkdir(parents=True,exist_ok=True)
    minute={}
    ticks=0;bad=0;duplicate=0;prev=None
    invalid={"parse":0,"negative_or_crossed_quote":0,"unordered_timestamp":0}
    # Legacy HistData archive may have multiple CSV entries.
    with zipfile.ZipFile(path) as zf:
        names=[x for x in zf.namelist() if x.lower().endswith(".csv") and not x.endswith("/")]
        if not names:raise ValueError("ZIP has no CSV tick data")
        for name in sorted(names):
            with zf.open(name) as buf:
                rows=csv.reader(io.TextIOWrapper(buf,encoding="utf-8-sig",errors="strict",newline=""))
                if kind=="exness":
                    first=next(rows)
                    keys={k.lower():i for i,k in enumerate(first)}
                    if not all(k in keys for k in ("timestamp","bid","ask")):raise ValueError("Exness CSV schema")
                else:keys={"timestamp":0,"bid":1,"ask":2}
                for r in rows:
                    if not r:continue
                    try:
                        dt=parse_dt(r[keys["timestamp"]],kind)
                        if dt.strftime("%Y-%m-%d")!=DAY:continue
                        bid=number(r[keys["bid"]]);ask=number(r[keys["ask"]])
                        if not (0<bid<=ask):
                            bad+=1;invalid["negative_or_crossed_quote"]+=1;continue
                        ms=int(dt.timestamp()*1000)
                        if prev is not None and ms<prev:
                            bad+=1;invalid["unordered_timestamp"]+=1;continue
                        if prev==ms:duplicate+=1
                        prev=ms
                        m=dt.strftime("%Y.%m.%d %H:%M")
                        if m not in minute:
                            minute[m]={"minute_utc":m,"ticks":0,"bid_open":bid,"ask_open":ask,
                                "bid_close":bid,"ask_close":ask,"bid_min":bid,"bid_max":bid,
                                "ask_min":ask,"ask_max":ask}
                        p=minute[m]
                        p["ticks"]+=1;p["bid_close"]=bid;p["ask_close"]=ask
                        p["bid_min"]=min(p["bid_min"],bid);p["bid_max"]=max(p["bid_max"],bid)
                        p["ask_min"]=min(p["ask_min"],ask);p["ask_max"]=max(p["ask_max"],ask)
                        ticks+=1
                    except (ValueError,IndexError,OverflowError):
                        bad+=1;invalid["parse"]+=1
    error_share=bad/(ticks+bad) if (ticks+bad) else 1.0
    print("VENDOR_DATA_QUALITY "+json.dumps({"kind":kind,"valid_rows":ticks,"invalid_rows":bad,"by_reason":invalid,"rejection_share":round(error_share,6)}),flush=True)
    if error_share>0.05:raise ValueError(f"{kind}: {bad} invalid rows exceed 5% quality ceiling")
    if ticks<1000 or len(minute)<120:raise ValueError(f"{kind}: insufficient target-day coverage ticks={ticks},m1={len(minute)}")
    fields=("minute_utc","ticks","bid_open","ask_open","bid_close","ask_close","bid_min","bid_max","ask_min","ask_max")
    with out.open("w",encoding="utf-8",newline="") as fh:
        w=csv.DictWriter(fh,fieldnames=fields);w.writeheader();w.writerows(minute[k] for k in sorted(minute))
    return {"kind":kind,"date_utc":DAY,"tick_count":ticks,"minutes":len(minute),
      "max_minutes_for_calendar_day":1440,"timestamp_basis":"UTC" if kind=="exness" else "EST_fixed_UTC-5_adjusted_to_UTC",
      "archive_sha256":hash_file(path),"archive_bytes":path.stat().st_size,
      "duplicate_timestamp_ms":duplicate,"invalid_rows":bad,"invalid_by_reason":invalid,
      "invalid_share_pct":round(100*error_share,4),"source_data_quality_clean":bad==0,
      "quote_statistics_filtered_invalid_rows":bad>0,"synthetic_ticks":False}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--zip",type=Path,required=True)
    p.add_argument("--kind",choices=("histdata","exness"),required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--manifest",type=Path,required=True)
    a=p.parse_args()
    r=audit(a.zip,a.kind,a.out)
    a.manifest.parent.mkdir(parents=True,exist_ok=True)
    a.manifest.write_text(json.dumps(r,indent=2)+"\n")
    print("VENDOR_QUOTE_AUDIT_OK "+json.dumps({"kind":r["kind"],"ticks":r["tick_count"],"minutes":r["minutes"],"timestamp":r["timestamp_basis"]}))
