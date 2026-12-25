#!/usr/bin/env python3
"""Replay frozen V3 training simulated trades against chronological Dukascopy quotes.

A quote-touch proxy only: NO broker fills, market depth, news filter or live
orders. The V3 simulator and its ledger remain unchanged for auditability.
"""
import argparse
import json
from pathlib import Path
import pandas as pd
from backtest_v3 import signals
from tick_parity_audit import normalize_ticks, compare_bars

TRAIN_FROM=pd.Timestamp("2023-01-01",tz="UTC")
TRAIN_TO=pd.Timestamp("2025-05-01",tz="UTC")
FX=18000.
COMMISSION=3.5
SLIP=0.05
OZ_PER_LOT=100.


def replay_one(trade, ticks, source, decisions):
    start=pd.Timestamp(trade["entry"])
    model_exit=pd.Timestamp(trade["exit"])
    if not (TRAIN_FROM<=start<=model_exit<TRAIN_TO) or start.date()!=model_exit.date():
        raise ValueError("Replay requires a same-day closed TRAINING trade")
    if start not in source.index or start not in decisions.index:
        raise ValueError("Missing timestamp in verified M1 or completed M5 signal")
    direction=int(trade["direction"])
    if direction not in (-1,1):
        raise ValueError("Invalid direction")
    signal=decisions.loc[start]
    if int(signal.signal)!=direction:
        raise ValueError("V3 trade does not match source signal")
    dist=1.5*float(signal.atr14)
    open_bar=source.loc[start]
    entry_m1=(open_bar.ask_open if direction==1 else open_bar.bid_open)+direction*SLIP
    stop=entry_m1-direction*dist
    take=entry_m1+direction*1.5*dist
    lot=float(trade["lot"])
    selected=ticks.loc[ticks.index>=start]
    if selected.empty or selected.index[0].floor("min")!=start:
        raise ValueError("No tick quote at M1 entry start")
    first=selected.iloc[0]
    entry_tick=(first.askPrice if direction==1 else first.bidPrice)+direction*SLIP
    # Replay strategy's actual frozen stop/take prices, not recompute them from
    # the tick-side entry. This isolates the M1-to-tick timing discrepancy.
    price=selected.bidPrice if direction==1 else selected.askPrice
    hit_stop=price.le(stop) if direction==1 else price.ge(stop)
    hit_take=price.ge(take) if direction==1 else price.le(take)
    hit=(hit_stop|hit_take).to_numpy().nonzero()[0]
    if len(hit)==0:
        return {"status":"no_stop_or_take_before_utc_midnight",
                "day":start.date().isoformat(),
                "entry_utc":start.isoformat(),
                "v3_exit_utc":model_exit.isoformat(),
                "v3_pnl_idr":float(trade["pnl_idr"]),
                "m1_entry":round(float(entry_m1),6),
                "first_tick_entry":round(float(entry_tick),6),
                "entry_quote_difference":round(float(entry_tick-entry_m1),6),
                "censored":True}
    k=int(hit[0])
    reason="stop" if bool(hit_stop.iloc[k]) else "take"
    first_hit=selected.index[k]
    quote=float(price.iloc[k])
    # Price at first crossing is not actual executable broker fill.
    quoted_exit=quote-direction*SLIP
    quote_pnl=((quoted_exit-entry_m1)*direction*lot*OZ_PER_LOT
               -2*COMMISSION*lot)*FX
    return {"status":"first_quote_touch",
            "day":start.date().isoformat(),
            "entry_utc":start.isoformat(),
            "v3_exit_utc":model_exit.isoformat(),
            "v3_reason":trade["reason"],
            "tick_first_touch_utc":first_hit.isoformat(),
            "tick_reason":reason,
            "reason_matches_v3":reason==trade["reason"],
            "exit_minute_matches_v3":first_hit.floor("min")==model_exit,
            "v3_pnl_idr":float(trade["pnl_idr"]),
            "tick_quote_pnl_idr":round(quote_pnl,2),
            "tick_quote_minus_v3_pnl_idr":round(quote_pnl-float(trade["pnl_idr"]),2),
            "m1_entry":round(float(entry_m1),6),
            "first_tick_entry":round(float(entry_tick),6),
            "entry_quote_difference":round(float(entry_tick-entry_m1),6),
            "v3_stop_price":round(stop,6),
            "v3_take_price":round(take,6),
            "first_touch_quote_price":round(quote,6),
            "censored":False,
            "not_broker_execution":True}


def run(args):
    selected=json.loads(args.selection.read_text())
    if selected["training_only"] is not True or selected["no_validation_or_holdout"] is not True:
        raise ValueError("Selection provenance missing")
    frame=pd.concat([pd.read_parquet(p) for p in args.parquets]).sort_index()
    frame=frame.loc[(frame.index>=TRAIN_FROM)&(frame.index<TRAIN_TO)]
    if frame.empty or frame.index.has_duplicates:
        raise ValueError("Invalid M1 training input")
    decision=signals(frame)
    rows=[]
    tick_metrics={}
    for sample in selected["samples"]:
        day=sample["day"]
        start=pd.Timestamp(day,tz="UTC")
        end=start+pd.Timedelta(days=1)
        if not (TRAIN_FROM<=start<end<=TRAIN_TO):
            raise ValueError("Selected tick date outside training")
        path=args.tick_directory/(day+".csv")
        ticks=normalize_ticks(path,start,end)
        source=frame.loc[(frame.index>=start)&(frame.index<end)]
        stats=compare_bars(ticks,source)
        # Fail closed on feed mismatch beyond one cent on any source minute.
        if stats["any_field_mismatch_gt_tolerance_minutes"]>0:
            raise ValueError(f"Tick vs M1 OHLC feed mismatch for {day}")
        tick_metrics[day]=stats
        rows.append(replay_one(sample["trade"],ticks,frame,decision))
    report={
        "training_only":True, "unmodified_v3_strategy":True,
        "broker_execution_parity_claimed":False,
        "selection":selected["selection_policy"],
        "notes":"One quote crossing is NOT a guaranteed trade fill; historical news absent",
        "sample_count":len(rows),
        "tick_quote_touch_count":sum(r["status"]=="first_quote_touch" for r in rows),
        "censored_count":sum(r["censored"] for r in rows),
        "exit_reason_mismatch_count":sum(r.get("reason_matches_v3") is False for r in rows),
        "exit_minute_mismatch_count":sum(r.get("exit_minute_matches_v3") is False for r in rows),
        "tick_m1_quality":tick_metrics,
        "per_trade":rows
    }
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print("REAL_SIGNAL_TICK_RECONCILIATION",json.dumps(report,sort_keys=True))


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--selection",required=True,type=Path)
    ap.add_argument("--parquets",nargs="+",required=True,type=Path)
    ap.add_argument("--tick-directory",required=True,type=Path)
    ap.add_argument("--output",required=True,type=Path)
    run(ap.parse_args())


if __name__=="__main__":
    main()
