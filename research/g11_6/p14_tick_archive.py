"""P14: strict, resumable monthly raw Dukascopy tick archive provenance.
No validation/holdout acquisition. Only the 28 frozen training months.
"""
import argparse,hashlib,json,re
from datetime import date
from pathlib import Path
import pandas as pd

TRAIN_START="2023-01";TRAIN_END="2025-04"
MONTH_PATTERN=re.compile(r"^20\d\d-(0[1-9]|1[0-2])$")
def validate_month(month):
    if not MONTH_PATTERN.fullmatch(month) or not TRAIN_START<=month<=TRAIN_END:
        raise ValueError("month outside frozen 2023-01..2025-04 training")
    y,m=map(int,month.split("-"))
    begin=date(y,m,1)
    end=date(y+1,1,1) if m==12 else date(y,m+1,1)
    return begin.isoformat(),end.isoformat()

def sha256(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def inspect_csv(path,month):
    start,end=validate_month(month)
    # Bounded memory, strict chronology and bid/ask sanity.
    prev=None;count=0;first=last=None;crossed=0;day_counts={}
    for chunk in pd.read_csv(path,chunksize=100000):
        if not {"timestamp","bidPrice","askPrice"}.issubset(chunk):
            raise ValueError("Dukascopy tick schema missing")
        ts=pd.to_datetime(chunk.timestamp,utc=True,unit="ms",errors="raise")
        if len(ts)==0:continue
        if ts.isna().any() or not ts.is_monotonic_increasing:
            raise ValueError("unordered or null timestamps")
        if prev is not None and ts.iloc[0]<prev:
            raise ValueError("timestamp regression across chunks")
        if (ts<pd.Timestamp(start,tz="UTC")).any() or (ts>=pd.Timestamp(end,tz="UTC")).any():
            raise ValueError("out of training month bounds")
        bid=pd.to_numeric(chunk.bidPrice,errors="raise")
        ask=pd.to_numeric(chunk.askPrice,errors="raise")
        if not (bid.gt(0)&ask.ge(bid)).all():
            raise ValueError("invalid or crossed quotes")
        for day,n in ts.dt.strftime("%Y-%m-%d").value_counts().items():
            day_counts[day]=day_counts.get(day,0)+int(n)
        first=first or ts.iloc[0].isoformat()
        last=ts.iloc[-1].isoformat()
        prev=ts.iloc[-1]
        count+=len(chunk)
    if count==0:raise ValueError("empty tick archive")
    return {"schema":1,"source":"dukascopy-node@1.52.0 XAUUSD tick bid/ask",
            "month":month,"start_inclusive":start,"end_exclusive":end,
            "ticks":count,"first_tick":first,"last_tick":last,
            "utc_days_with_quotes":len(day_counts),
            "daily_tick_counts":dict(sorted(day_counts.items())),
            "raw_sha256":sha256(path),"file_bytes":path.stat().st_size,
            "training_only":True,"validation_accessed":False,
            "holdout_accessed":False,"gap_audit":"daily_counts_only_not_full_coverage",
            "ready_for_multiyear_backtest":False}

def verify(path,manifest):
    report=json.loads(Path(manifest).read_text())
    expected=inspect_csv(path,report["month"])
    if any(report.get(k)!=expected[k] for k in
           ("month","raw_sha256","ticks","file_bytes","first_tick","last_tick")):
        raise ValueError("manifest SHA256 or coverage mismatch")
    return expected

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--month",required=True)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--verify",action="store_true")
    a=p.parse_args()
    validate_month(a.month)
    if a.verify:
        report=verify(a.input,a.manifest)
    else:
        report=inspect_csv(a.input,a.month)
        a.manifest.parent.mkdir(parents=True,exist_ok=True)
        a.manifest.write_text(json.dumps(report,indent=2)+"\n")
    print("P14_MONTH_VERIFIED",report["month"],report["ticks"],report["raw_sha256"])
if __name__=="__main__":main()
