"""Pre-registered temporal EMA confirmation near G11#6's existing BUY signal.

EMA crossover must have been observed on a completed M5 decision bar
no more than 5*(window-1) minutes before a Donchian+volume signal.
No future data, data gaps cannot extend the window, and no order policy changes.
"""
import hashlib
import json
from pathlib import Path

import pandas as pd

from backtest_v3 import simulate
from strategy_lab import START,END,strategy_signals,candidate_id
from research.g11_6.ablation import SOURCE,BASE_ID,variants
from research.g11_6.entry_funnel import only_buy

WINDOWS=(1,2,3,6,12)
MIN_TRADES=300

def delayed_cross_conjunction(dv,ema,window):
    """Join decisions at the same fully closed M5 timestamps, then look backward."""
    if window not in WINDOWS:
        raise ValueError("Window not preregistered")
    if not dv.index.equals(ema.index) or not dv.index.is_unique or not dv.index.is_monotonic_increasing:
        raise ValueError("Different or unordered M5 decision timestamps")
    if dv.index.tz is None or "segment" not in dv or "segment" not in ema:
        raise ValueError("Timezone/segment missing")
    if not dv["segment"].equals(ema["segment"]):
        raise ValueError("Temporal crossover segment mismatch")
    is_cross=ema.signal.eq(1)
    out=dv.copy()
    # Exact last completed crossover timestamp within each historical segment.
    stamps=pd.Series(dv.index,index=dv.index)
    seen=stamps.where(is_cross).groupby(dv["segment"]).ffill()
    age=stamps-seen
    valid=(seen.notna() & age.ge(pd.Timedelta(0)) &
        age.le(pd.Timedelta(minutes=5*(window-1))))
    out["signal"]=(dv.signal.eq(1)&valid).astype("int8")
    return out

def main():
    source=json.loads(SOURCE.read_text())
    if candidate_id(source["candidate"])!=BASE_ID:
        raise ValueError("G11#6 frozen source changed")
    files=[Path(f"input/{year}.parquet") for year in (2023,2024,2025)]
    digests={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    if digests!=source["data_sha256"]:
        raise ValueError("Historical training dataset changed")
    frame=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    frame=frame.loc[(frame.index>=START)&(frame.index<END)]
    if len(frame)<500000 or frame.index.has_duplicates or frame.index.tz is None:
        raise ValueError("Invalid training-only M1 data")
    a=variants(source["candidate"])["A_buy_only"]
    dv=strategy_signals(frame,only_buy(a,("donchian_cross","volume_surge")))
    ema=strategy_signals(frame,only_buy(a,("ema_cross",)))
    full=strategy_signals(frame,a)
    output=Path("temporal-output")
    output.mkdir(exist_ok=True)
    rows=[]
    md=["# G11#6 temporal EMA crossover exploration","",
        "Only training Jan 2023–Apr 2025. No validation or holdout; no strategy promotion.",
        "Window = current closed M5 plus preceding complete 5-minute bars, without crossing gaps.",
        "Shadow uses synthetic fractional lots and disabled DD stops; not executable.","",
        "| EMA window | BUY signal candles | Normal trades | Normal PF | Normal DD | Halted | Shadow trades | Shadow PF | Stress PF |",
        "|---:|---:|---:|---:|---:|---|---:|---:|---:|"]
    for window in WINDOWS:
        decision=delayed_cross_conjunction(dv,ema,window)
        if window==1:
            pd.testing.assert_series_equal(decision.signal,full.signal,check_dtype=False)
        normal=simulate(frame,decision,3.5,.05,exit_policy=a["exit"])
        shadow=simulate(frame,decision,3.5,.05,risk=.001,diagnostic_only=True,exit_policy=a["exit"])
        stress=simulate(frame,decision,7,.10,exit_policy=a["exit"])
        fields=("trades","profit_factor","net_closed_pnl_idr","max_equity_drawdown_estimate","halted_by_total_dd")
        row={"window_m5_bars":window,
            "buy_signal_candles":int(decision.signal.eq(1).sum()),
            "normal":{k:normal.get(k) for k in fields},
            "shadow":{k:shadow.get(k) for k in fields},
            "cost_stress":{k:stress.get(k) for k in fields},
            "sample_sufficient":normal["trades"]>=MIN_TRADES and shadow["trades"]>=MIN_TRADES,
            "strategy_approved":False,"training_only":True,"validation_evaluated":False,
            "holdout_evaluated":False}
        if window==1 and (
            abs(normal["profit_factor"]-1.4729301530252779)>1e-6 or
            abs(shadow["profit_factor"]-1.0990240585590325)>1e-6):
            raise ValueError("Original G11#6-A baseline differs")
        rows.append(row)
        (output/f"window_{window}.json").write_text(json.dumps(row,indent=2,allow_nan=False)+"\n")
        vals=[window,row["buy_signal_candles"],normal["trades"],normal["profit_factor"],
            normal["max_equity_drawdown_estimate"],normal["halted_by_total_dd"],
            shadow["trades"],shadow["profit_factor"],stress["profit_factor"]]
        md.append("| "+" | ".join(str(round(v,4)) if type(v) is float else str(v) for v in vals)+" |")
        print("TEMPORAL",window,json.dumps(row,allow_nan=False),flush=True)
    result={"schema_version":1,"source_candidate_id":BASE_ID,"candidate_id":candidate_id(a),
        "training_only":True,"validation_evaluated":False,"holdout_evaluated":False,
        "strategy_approved":False,"no_automatic_promotion":True,
        "risk_policy_unchanged":True,"data_sha256":digests,"results":rows,
        "caveat":"Exploratory training sweep. Repeated trials are subject to selection bias."}
    (output/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    (output/"README.md").write_text("\n".join(md)+"\n")

if __name__=="__main__":
    main()
