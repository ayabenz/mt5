"""P14 intraday tick gap diagnostics for authenticated training archives.

Gaps during UTC business hours are suspicious, not proof of missing market
data. This scanner never reconstructs ticks or silently interpolates data.
Broker market calendar and scheduled trading breaks must be checked separately.
"""
import argparse,gzip,hashlib,json
from pathlib import Path
import pandas as pd
from research.g11_6.p14_tick_archive import validate_month

def analyze(path,manifest_path):
    manifest=json.loads(Path(manifest_path).read_text())
    month=manifest.get("month")
    validate_month(month)
    with gzip.open(path,"rt",encoding="utf-8") as check:
        header=[x.strip() for x in check.readline().strip().split(",")]
    volume_present=all(x in header for x in ("bidVolume","askVolume"))
    if ("bidVolume" in header)!=("askVolume" in header):
        raise ValueError("partial volume schema; cannot trust volume analysis")
    needed=["timestamp","bidPrice","askPrice"]
    if volume_present:needed.extend(["bidVolume","askVolume"])
    first=None;last=None;previous=None;count=0
    volume_rows=0
    large=[];active_gap_count=0;all_gap_count=0
    digest=hashlib.sha256()
    with gzip.open(path,"rb") as raw:
        class HashingReader:
            def __init__(self,source):self.source=source
            def read(self,n=-1):
                b=self.source.read(n)
                digest.update(b)
                return b
        reader=HashingReader(raw)
        for chunk in pd.read_csv(reader,chunksize=200000,usecols=needed):
            if volume_present:
                if chunk[["bidVolume","askVolume"]].isna().any().any() or (chunk[["bidVolume","askVolume"]]<0).any().any():
                    raise ValueError("invalid or negative bid/ask tick volume")
                volume_rows+=len(chunk)
            ts=pd.to_datetime(chunk.timestamp,unit="ms",utc=True,errors="raise")
            if ts.empty:continue
            if not ts.is_monotonic_increasing:
                raise ValueError("timestamp regression in shard")
            if previous is not None and ts.iloc[0]<previous:
                raise ValueError("timestamp regression across chunks")
            if (chunk.bidPrice<=0).any() or (chunk.askPrice<chunk.bidPrice).any():
                raise ValueError("invalid bid/ask")
            if previous is not None:
                left=pd.DatetimeIndex([previous]).append(pd.DatetimeIndex(ts))
            else:
                left=pd.DatetimeIndex(ts)
            diffs=left.to_series().diff()
            bigger=diffs[diffs>pd.Timedelta(minutes=1)]
            all_gap_count+=len(bigger)
            for right,delta in bigger.items():
                left_time=right-delta
                # Only consider strict UTC weekday business hours, both sides.
                regular=(left_time.dayofweek<5 and right.dayofweek<5
                        and 8<=left_time.hour<20 and 8<=right.hour<20)
                if regular:
                    active_gap_count+=1
                    large.append({"start":left_time.isoformat(),
                                  "end":right.isoformat(),"gap_seconds":round(delta.total_seconds(),3)})
            if first is None:first=ts.iloc[0].isoformat()
            previous=ts.iloc[-1]
            last=previous.isoformat()
            count+=len(ts)
    if digest.hexdigest()!=manifest["raw_sha256"] or count!=manifest["ticks"]:
        raise ValueError("decompressed tick SHA256/count differs from Drive manifest")
    if first!=manifest["first_tick"] or last!=manifest["last_tick"]:
        raise ValueError("tick boundaries differ from manifest")
    top=sorted(large,key=lambda x:-x["gap_seconds"])[:30]
    return {"month":month,"training_only":True,"raw_sha256_verified":True,
            "ticks":count,"source_volume_columns_present":volume_present,
            "nonnegative_volume_rows_verified":volume_rows,
            "source_volume_units_broker_equivalence_unverified":True,
            "total_gaps_over_60s":all_gap_count,
            "weekday_business_hour_gaps_over_60s":active_gap_count,
            "largest_30_suspect_gaps":top,
            "broker_calendar_verified":False,
            "full_coverage_verified":False,
            "holdout_evaluated":False,
            "classification":"suspected gaps only; no interpolation or trading certification"}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archive",required=True,type=Path)
    p.add_argument("--manifest",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    result=analyze(a.archive,a.manifest)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("P14_GAP_AUDIT",result["month"],result["ticks"],
          "active_hour_gaps",result["weekday_business_hour_gaps_over_60s"],
          "verified_raw_sha256",result["raw_sha256_verified"],
          "volume_columns_present",result["source_volume_columns_present"])
if __name__=="__main__":main()
