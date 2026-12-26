"""Causal entry-funnel diagnostics for G11#6.

Unpack the three original BUY predicates to identify signal starvation.
This produces counts and conditional intersections, never a trading strategy
selection, and never accesses validation/holdout.
"""
import copy
import hashlib
import json
from pathlib import Path
import pandas as pd
from strategy_lab import START,END,candidate_id,strategy_signals,validate
from research.g11_6.ablation import SOURCE,BASE_ID,variants

PREDICATES=("donchian_cross","volume_surge","ema_cross")
COMBINATIONS=(
    ("donchian_cross",),
    ("volume_surge",),
    ("ema_cross",),
    ("donchian_cross","volume_surge"),
    ("donchian_cross","ema_cross"),
    ("volume_surge","ema_cross"),
    PREDICATES,
)

def only_buy(base,names):
    if not names or any(name not in PREDICATES for name in names) or len(set(names))!=len(names):
        raise ValueError("Unknown diagnostic predicates")
    c=copy.deepcopy(base)
    atoms=dict(zip(PREDICATES,c["buy_rule"]["args"]))
    c["buy_rule"]=(copy.deepcopy(atoms[names[0]]) if len(names)==1
                   else {"op":"and","args":[copy.deepcopy(atoms[x]) for x in names]})
    return validate(c)

def generate(frame,base):
    if frame.index.tz is None or frame.index.has_duplicates:
        raise ValueError("Invalid M1 source")
    all_signals={}
    for combination in COMBINATIONS:
        key="__".join(combination)
        candidate=only_buy(base,combination)
        signals=strategy_signals(frame,candidate)
        observed=signals["signal"].eq(1)
        times=signals.index[observed]
        all_signals[key]={
            "predicate_names":list(combination),
            "candidate_id":candidate_id(candidate),
            "eligible_signal_candles":int(observed.sum()),
            "by_decision_year":{str(y):int((times.year==y).sum()) for y in (2023,2024,2025)},
            "first_decision":times[0].isoformat() if len(times) else None,
            "last_decision":times[-1].isoformat() if len(times) else None}
        print("ENTRY_FUNNEL",key,all_signals[key]["eligible_signal_candles"],flush=True)
    full=all_signals["__".join(PREDICATES)]
    if full["candidate_id"]!=candidate_id(base):
        raise ValueError("Full conjunction did not reproduce original BUY only")
    if any(r["eligible_signal_candles"]<full["eligible_signal_candles"]
           for r in all_signals.values()):
        raise ValueError("AND intersection exceeds subset: causal consistency error")
    return {"training_only":True,"validation_evaluated":False,"holdout_evaluated":False,
        "strategy_approved":False,"eligible_for_promotion":False,
        "no_order_execution":True,"hypothesis_generation_only":True,
        "full_candidate_id":candidate_id(base),
        "decision_bar":"closed_M5",
        "results":all_signals,
        "limitation":"Counts are correlated signal candles, not independent closed trades. No viability inference."}

def main():
    source=json.loads(SOURCE.read_text())
    if candidate_id(source["candidate"])!=BASE_ID:
        raise ValueError("G11#6 original mutated")
    files=[Path(f"input/{year}.parquet") for year in (2023,2024,2025)]
    digests={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    if digests!=source["data_sha256"]:
        raise ValueError("Frozen training shards mismatch")
    frame=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    frame=frame.loc[(frame.index>=START)&(frame.index<END)]
    if len(frame)<500000 or frame.index.has_duplicates:
        raise ValueError("Invalid training sample")
    base=variants(source["candidate"])["A_buy_only"]
    report=generate(frame,base)
    report["data_sha256"]=digests
    out=Path("entry-funnel-output");out.mkdir(exist_ok=True)
    (out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    lines=["# G11#6 BUY entry signal funnel — training only","",
         "Diagnostic counts only. This report does NOT identify a profitable strategy.","",
         "| BUY predicates | M5 signal candles | 2023 | 2024 | Jan–Apr 2025 |",
         "|---|---:|---:|---:|---:|"]
    for name,row in report["results"].items():
        year=row["by_decision_year"]
        lines.append("| "+name.replace("__"," + ")+" | "+
           f"{row['eligible_signal_candles']} | {year['2023']} | {year['2024']} | {year['2025']} |")
    (out/"README.md").write_text("\n".join(lines)+"\n")

if __name__=="__main__":main()
