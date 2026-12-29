#!/usr/bin/env python3
"""P3: deterministic fault injection into M5 callback *delivery* (not market data).
Replays preserved as-of snapshots and same closed-bar surrogate quotes in historical
order. Establishes recovery/parity when INPUT HISTORY IS BUFFERED; does not claim
real skipped-tick recovery, actual trade fills, or live MT5 restart parity.
"""
import argparse,csv,hashlib,json,random
from collections import Counter
from pathlib import Path
from replay_v57_p2_asof import Replay,read_rows,validate_asof

def replay_surrogate(rows,keep,point,mode):
    eng=Replay(point)
    pending=[]
    delivered=0
    skipped=0
    batches=0
    max_batch=0
    for idx,row in enumerate(rows):
        # This is a surrogate snapshot quote, NOT historical bid/ask at the callback.
        # It is shared identically among reference/fault scenarios.
        mid=float(row["m5_c"])
        bid=mid-.13
        ask=mid+.13
        now=int(row["observed_tick_msc"])
        pending.append((row,now,bid,ask))
        if not keep(idx) and idx!=len(rows)-1:
            skipped+=1
            continue
        batches+=1
        max_batch=max(max_batch,len(pending))
        if mode=="latest":
            records=[pending[-1]]
        else:
            records=list(pending)
        for r,ts,b,a in records:
            eng.on_bar(r,ts,b,a)
            eng.on_tick(ts,b,a)
            delivered+=1
        pending.clear()
    if pending: raise ValueError("Pending buffers were lost at end of replay")
    return eng,dict(delivered=delivered,skipped_callbacks=skipped,
                    batches=batches,max_batch_size=max_batch)
def signal_sig(eng):
    return [(e["kind"],e["direction"],e["phase"],e["bar_time"],e["tick_time_msc"],
             e["zone_low"],e["zone_high"],e["sl"],e["tp1"],e["tp2"])
             for e in eng.events if e["phase"] in ("ACTIVATED","WARNING")]
def run(asof,report,seed):
    rows=read_rows(asof)
    natural_gaps=validate_asof(rows)
    digest=hashlib.sha256(Path(asof).read_bytes()).hexdigest()
    reference,base=replay_surrogate(rows,lambda idx:True,.01,"full")
    reference_sig=signal_sig(reference)
    if not reference_sig:
        raise ValueError("Reference replay has no signals; test cannot establish behavior")
    records=[]
    for rate in (.05,.10,.25):
        rng=random.Random(seed+int(rate*1000))
        dropped={i for i in range(1,len(rows)-1) if rng.random()<rate}
        keep=lambda idx:idx not in dropped
        recovered,details=replay_surrogate(rows,keep,.01,"full")
        latest,naive=replay_surrogate(rows,keep,.01,"latest")
        observed=signal_sig(recovered)
        ok=observed==reference_sig
        same_lifecycle=recovered.events==reference.events
        latest_diff=sum((Counter(signal_sig(latest))-Counter(reference_sig)).values())+sum((Counter(reference_sig)-Counter(signal_sig(latest))).values())
        records.append(dict(injected_drop_fraction=rate,
             skipped_callback_count=details["skipped_callbacks"],
             backfilled_m5=details["delivered"]-details["batches"],
             maximum_buffered_history=details["max_batch_size"],
             independent_reference_events=len(reference_sig),
             recovered_events=len(observed),
             recovered_signature_exact=ok,
             recovered_lifecycle_exact=same_lifecycle,
             latest_only_event_difference=latest_diff))
        if not ok or not same_lifecycle or latest_diff==0:
            raise AssertionError("Callback-recovery parity or naive loss detection failed at "+str(rate))
    result={"status":"P3_BUFFERED_M5_CALLBACK_FAULT_INJECTION_PASS",
       "scope":"Surrogate close-bar quotes, not historical tick execution or actual late callback arrival",
       "source_asof_sha256":digest,"closed_m5_rows":len(rows),
       "naturally_backfilled_in_p2_source":natural_gaps,
       "reference_signal_events":len(reference_sig),"seed":seed,"runs":records,
       "limitations":[
          "All historical M5 snapshots and surrogate quotes are preserved in the buffer",
          "A true MT5 terminal that loses raw intermediary ticks cannot recover genuine tick-level fills",
          "Late callback backfill uses each bar's historic snapshot, not a future HTF candle",
          "Full native demo order execution parity remains pending"
        ]}
    Path(report).parent.mkdir(parents=True,exist_ok=True)
    Path(report).write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--asof",required=True)
    p.add_argument("--report",required=True)
    p.add_argument("--seed",type=int,default=20250331)
    a=p.parse_args();run(a.asof,a.report,a.seed)
