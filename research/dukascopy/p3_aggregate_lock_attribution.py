#!/usr/bin/env python3
"""Merge P3 actual per-tester lock counters. M5 bar *5 is a count of blocked
market minutes, not wall-clock duration across weekends/no-data periods.
"""
import argparse,csv,json
from pathlib import Path
YEARS=(2023,2024,2025,2026)
KEYS=("daily_only_bars","total_only_bars","both_bars","unlocked_bars","daily_events","total_events","daily_resets")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    rows=[]
    for year in YEARS:
        f=a.input/f"risk-lock-{year}.json"
        if not f.exists():raise ValueError("P3 missing year "+str(year))
        r=json.loads(f.read_text(encoding="utf-8-sig"))
        if r.get("year")!=year or not r.get("trades_unchanged"):
            raise ValueError("P3 account/execution provenance mismatch year "+str(year))
        x=r["lock_summary"]
        if any(k not in x for k in KEYS):raise ValueError("Incomplete P3 counters")
        row={"year":year}
        row.update({k:int(x[k]) for k in KEYS})
        row["blocked_market_minutes"]=5*(row["daily_only_bars"]+row["total_only_bars"]+row["both_bars"])
        row["blocked_market_hours"]=round(row["blocked_market_minutes"]/60,2)
        row["first_daily_lock"]=x.get("first_daily")
        row["first_total_lock"]=x.get("first_total")
        row["trades"]=int(r["closed_trades"])
        rows.append(row)
    totals={k:sum(row[k] for row in rows) for k in KEYS}
    totals["blocked_market_minutes"]=sum(row["blocked_market_minutes"] for row in rows)
    out={"status":"complete","model":"M1 OHLC generated ticks; native broker quotes unavailable",
         "test_years":list(YEARS),"annual":rows,"sum":totals,
         "duration_definition":"M5 candles blocked × 5 = market-data clock minutes, NOT calendar hours nor total time EA was stopped",
         "first_blocker_order":"daily or total lock before session, spread, position, news and raw signal",
         "trade_execution_changed":False,"real_tick_validation_claimed":False,
         "news_filter_historically_validated":False}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(out,indent=2)+"\n",encoding="utf-8")
    with a.output.with_suffix(".csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader();w.writerows(rows)
    print("P3_LOCK_ATTRIBUTION_AGGREGATED years=4 daily_only="+str(totals["daily_only_bars"])+" total_only="+str(totals["total_only_bars"])+" both="+str(totals["both_bars"]))
if __name__=="__main__":main()
