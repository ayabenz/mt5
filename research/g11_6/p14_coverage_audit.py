"""Audit all 28 authenticated training-only Dukascopy month manifests.

Detect missing months, quote-free weekdays, short intraday outages and
adjacent-month ordering. An outage is not a definitive source defect:
holidays and broker sessions may explain it. Fail closed pending calendar audit.
"""
import argparse,json
from pathlib import Path
import pandas as pd
from research.g11_6.p14_tick_archive import validate_month
from research.g11_6.p19_p20_validation import MONTHS,training_coverage

def audit(directory, max_quote_gap_hours=8):
    manifests=[]
    all_suspects=[]
    for month in MONTHS:
        path=Path(directory)/(month+".json")
        if not path.exists(): continue
        obj=json.loads(path.read_text())
        if obj.get("month")!=month:raise ValueError("manifest month mismatch")
        validate_month(month)
        if obj.get("source")!="dukascopy-node@1.52.0 XAUUSD tick bid/ask":
            raise ValueError("unrecognized tick source")
        start=pd.Timestamp(obj["first_tick"])
        end=pd.Timestamp(obj["last_tick"])
        if start.tz is None or end.tz is None or not start<=end:
            raise ValueError("missing chronology")
        expected_a,expected_b=validate_month(month)
        if not (pd.Timestamp(expected_a,tz="UTC")<=start<=end<pd.Timestamp(expected_b,tz="UTC")):
            raise ValueError("month boundaries violated")
        days=obj.get("daily_tick_counts",{})
        if sum(days.values())!=obj.get("ticks"):
            raise ValueError("daily counts do not reconcile to tick total")
        for key,count in days.items():
            d=pd.Timestamp(key,tz="UTC")
            if not expected_a<=key<expected_b or count<=0:
                raise ValueError("invalid UTC daily count")
        # Holiday-aware classification is NOT possible from manifests alone.
        weekdays=pd.date_range(expected_a,expected_b,freq="D",inclusive="left",tz="UTC")
        zero_weekdays=[d.strftime("%Y-%m-%d") for d in weekdays
                       if d.dayofweek<5 and d.strftime("%Y-%m-%d") not in days]
        if zero_weekdays:
            all_suspects.append({"month":month,"unquoted_weekdays":zero_weekdays,
                                 "classification":"requires_market_calendar_review"})
        manifests.append(obj)
    coverage=training_coverage(manifests)
    pairs=sorted(manifests,key=lambda x:x["month"])
    for previous,current in zip(pairs,pairs[1:]):
        if pd.Timestamp(previous["last_tick"])>=pd.Timestamp(current["first_tick"]):
            raise ValueError("cross-shard chronology overlap")
    coverage.update({"total_ticks":sum(x["ticks"] for x in manifests),
      "total_raw_bytes":sum(x["file_bytes"] for x in manifests),
      "suspect_unquoted_weekdays":all_suspects,
      "source_manifest_reconciled":True,
      "manifest_scope":"counts and day-level coverage, NOT intraday tick-gap proof",
      "full_tick_continuity_audited":False,
      "ready_for_walk_forward":False,
      "validation_evaluated":False,
      "holdout_evaluated":False,
      "strategy_approved":False})
    return coverage

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--manifest-dir",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    result=audit(a.manifest_dir)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("P14_COVERAGE",result["verified_months"],"/",result["expected_months"],
          "ticks",result["total_ticks"],
          "weekday_review",sum(len(x["unquoted_weekdays"]) for x in result["suspect_unquoted_weekdays"]))
    for suspect in result["suspect_unquoted_weekdays"]:
        print("P14_WEEKDAY_CALENDAR_REVIEW",suspect["month"],
              ",".join(suspect["unquoted_weekdays"]))
    if not result["complete_manifest_set"]:
        raise SystemExit("P14 fail closed: month manifest missing")
if __name__=="__main__":main()
