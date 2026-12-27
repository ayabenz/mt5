"""P17: Python tick Renko vs MQL5 tester log parity (must be real log).

Never equate a MetaEditor compile with event parity. No MQL tester log means
FAIL-CLOSED, not success. The comparison is exact UTC millisecond/side/bricks.
"""
import argparse,json,re
from pathlib import Path
from research.g11_6.p7_tick_engine import tick_events
from research.g11_6.japanese_tick_parity import load_ticks

PATTERN=re.compile(r"JAPANESE_RENKO_TICK_EVENT;ms=(\d+);side=(-?\d+);bricks=(\d+);bid=([\d.]+)")
def parse_mql_events(text):
    rows=[]
    for line in text.splitlines():
        m=PATTERN.search(line)
        if m:
            rows.append((int(m.group(1)),int(m.group(2)),int(m.group(3)),float(m.group(4))))
    return rows

def compare(ticks,mql_text):
    python_events=tick_events(ticks,2.)
    actual=[(e.timestamp.value//1_000_000,e.side,e.bricks,round(e.bid,5))
            for e in python_events]
    mql=[(x[0],x[1],x[2],round(x[3],5)) for x in parse_mql_events(mql_text)]
    if not mql:
        return {"passed":False,"reason":"missing_real_mql_tick_event_log",
                "python_events":len(actual),"mql_events":0}
    if len(mql)!=len(set(mql)):
        return {"passed":False,"reason":"duplicated_mql_tick_events",
                "python_events":len(actual),"mql_events":len(mql)}
    return {"passed":actual==mql,
            "reason":"exact_match" if actual==mql else "timestamp_side_bricks_or_bid_mismatch",
            "python_events":len(actual),"mql_events":len(mql),
            "first_difference":next((i for i,(a,b) in enumerate(zip(actual,mql)) if a!=b),None),
            "warning":"Even perfect indicator event parity is NOT broker fill/margin/position parity."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--ticks",type=Path,required=True)
    p.add_argument("--mql-log",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    report=compare(load_ticks(a.ticks),a.mql_log.read_text(errors="replace"))
    report.update({"training_only":True,"broker_execution_approved":False,
                   "independent_validation":False})
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+"\n")
    print("P17_MQL_PARITY",report)
    if not report["passed"]:raise SystemExit(1)
if __name__=="__main__":main()
