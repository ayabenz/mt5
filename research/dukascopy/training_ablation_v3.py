#!/usr/bin/env python3
"""Frozen, training-only four-arm causal-filter ablation for Dukascopy V3.

No grid search, no parameter tuning, no validation/holdout reads. Reports
trade-level features and per-year comparison for transparent diagnosis.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from backtest_v3 import signals, simulate

TRAIN_START = pd.Timestamp("2023-01-01", tz="UTC")
TRAIN_END = pd.Timestamp("2025-05-01", tz="UTC")
FROZEN_FILTERS = (
    ("baseline", None),
    ("relative_volume_ge_1p2", "rel_volume"),
    ("body_strength_ge_0p50", "body_strength"),
    ("both_filters", "both"),
)


def enrich_causal_features(bars):
    """Only completed M5 candles at decision timestamp; no future observations."""
    from backtest_v3 import closed_bars
    m5 = closed_bars(bars, "5min", 5)
    m5["quote_volume"] = m5["bid_volume"] + m5["ask_volume"]
    # Past-only denominator (20 completed prior M5 bars).
    past_mean = m5["quote_volume"].shift(1).rolling(20, min_periods=20).mean()
    m5["rel_volume"] = (m5["quote_volume"] / past_mean.where(past_mean.gt(0))).replace(
        [np.inf, -np.inf], np.nan)
    m5["body_strength"] = (m5["bid_close"] - m5["bid_open"]).abs() / (
        m5["bid_high"] - m5["bid_low"]).replace(0, np.nan)
    # A trailing filter can only read features from a candle that closed at
    # t, exactly when a potential order starts on the next M1 open.
    m5.index = m5.index + pd.Timedelta(minutes=5)
    return m5[["rel_volume", "body_strength"]]


def filtered_signals(source, filter_name):
    enriched = source.copy()
    if filter_name is None:
        return enriched
    if filter_name == "rel_volume":
        allow = enriched.rel_volume.ge(1.2)
    elif filter_name == "body_strength":
        allow = enriched.body_strength.ge(.50)
    elif filter_name == "both":
        allow = enriched.rel_volume.ge(1.2) & enriched.body_strength.ge(.50)
    else:
        raise ValueError("Unregistered filter")
    enriched.loc[~allow, "signal"] = 0
    return enriched


def summarize_ledger(trades):
    by_year = {}
    by_direction = {}
    by_hour = {}
    for t in trades:
        y = t["entry"][:4]
        direction = "BUY" if t["direction"] == 1 else "SELL"
        h = str(t["entry_hour_utc"]).zfill(2)
        for dest, key in ((by_year, y), (by_direction, direction), (by_hour, h)):
            v = dest.setdefault(key, {"trades":0, "net_idr":0., "wins":0, "stops":0})
            v["trades"] += 1
            v["net_idr"] += t["pnl_idr"]
            v["wins"] += int(t["pnl_idr"] > 0)
            v["stops"] += int(t["reason"] == "stop")
    for groups in (by_year, by_direction, by_hour):
        for v in groups.values():
            v["net_idr"] = round(v["net_idr"],2)
    return {"year":by_year, "direction":by_direction, "entry_hour_utc":by_hour}


def year_counts(frame, signal_only=False):
    """Report real source-year coverage and completed M5 signal counts, no tuning."""
    idx=frame.index
    if signal_only:
        idx=frame.index[frame["signal"].ne(0)]
    return {str(year):int((idx.year==year).sum()) for year in (2023,2024,2025)}


def first_total_drawdown_stop(result):
    return next((e.get("time") for e in result.get("risk_events",[])
                 if e.get("type")=="max_10pct"),None)


def isolated_training_years(frame, candidate, commission=3.5, slippage=.05):
    """Non-continuous, training-only yearly diagnostic with ORIGINAL risk limits."""
    bounds=(("2023","2023-01-01","2024-01-01"),
            ("2024","2024-01-01","2025-01-01"),
            ("2025","2025-01-01","2025-05-01"))
    rows={}
    for year,start,end in bounds:
        lo=pd.Timestamp(start,tz="UTC")
        hi=pd.Timestamp(end,tz="UTC")
        bars=frame.loc[(frame.index>=lo)&(frame.index<hi)]
        decisions=candidate.loc[(candidate.index>=lo)&(candidate.index<hi)]
        if bars.empty:
            rows[year]={"status":"no_source_bars","m1_bars":0,
                        "independent_equity_reset":True}
            continue
        # simulate() resets state for each diagnostic year; it keeps the
        # same 2%/trade and 5% daily and 10% total drawdown protections.
        result=simulate(bars,decisions,commission,slippage,include_trades=True)
        trades=result.pop("trade_ledger")
        r_values=[t["realized_r_multiple"] for t in trades]
        rows[year]={"status":"independent_training_diagnostic",
                    "m1_bars":len(bars),
                    "trades":result["trades"],
                    "mean_realized_r_multiple":round(sum(r_values)/len(r_values),6) if r_values else None,
                    "stop_trades":sum(t["reason"]=="stop" for t in trades),
                    "take_trades":sum(t["reason"]=="take" for t in trades),
                    "net_closed_pnl_idr":result["net_closed_pnl_idr"],
                    "profit_factor":result["profit_factor"],
                    "max_equity_drawdown_estimate":result["max_equity_drawdown_estimate"],
                    "halted_by_total_dd":result["halted_by_total_dd"],
                    "independent_equity_reset":True}
    return rows


def run_archive(inputs, output):
    selected = [p for p in inputs if p.stem in {"2023","2024","2025"}]
    if len(selected) != 3 or {p.stem for p in selected} != {"2023","2024","2025"}:
        raise ValueError("Training research requires exactly the 2023,2024,2025 archive shards")
    frame = pd.concat([pd.read_parquet(p) for p in selected]).sort_index()
    frame = frame.loc[(frame.index >= TRAIN_START) & (frame.index < TRAIN_END)]
    if frame.empty or frame.index.has_duplicates or frame.index.tz is None:
        raise ValueError("Corrupt chronological training input")
    if len(frame) < 500_000:
        raise ValueError("Training coverage unexpectedly low")
    original = signals(frame)
    features = enrich_causal_features(frame)
    original = original.join(features, how="left")
    if len(original) != len(original.index.unique()):
        raise ValueError("Duplicate decision timestamp")
    audit = {
        "research_only":True, "selection_approved":False,
        "training_start":"2023-01-01", "training_end_exclusive":"2025-05-01",
        "training_data_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in selected},
        "candidate_status":"V3_EXECUTION_CORRECTION_FROZEN_4_ARM_NO_TUNING",
        "market_data":"Dukascopy M1 BID/ASK OHLCV",
        "assumptions":"Bar-based entry-minute stop-first; adverse equity DD; no historical news, no BE/trailing; no tick parity",
        "cost_scenario":{"commission_usd_per_lot_per_side":3.5,
                         "slippage_usd_per_oz":.05, "fixed_usdidr":18000,
                         "not_verified_broker_costs":True},
        "thresholds":{"rel_volume":1.2, "body_strength":.5,
                      "rel_volume_denominator":"mean of 20 prior completed M5 bars"},
        "m5_signals_unfiltered":int(original.signal.ne(0).sum()),
        "training_m1_bars_by_year":year_counts(frame),
        "m5_signals_unfiltered_by_year":year_counts(original,signal_only=True),
        "arms":{}
    }
    for name, kind in FROZEN_FILTERS:
        candidate = filtered_signals(original, kind)
        result = simulate(frame, candidate, 3.5, .05, include_trades=True)
        ledger = result.pop("trade_ledger")
        result["summary"] = summarize_ledger(ledger)
        result["m5_signals_after_filter"] = int(candidate.signal.ne(0).sum())
        result["m5_signals_by_year"] = year_counts(candidate,signal_only=True)
        result["first_total_drawdown_event_utc"] = first_total_drawdown_stop(result)
        result["isolated_years"] = isolated_training_years(frame,candidate)
        result["trade_ledger"] = ledger
        audit["arms"][name] = result
        print("DUKASCOPY_FROZEN_ARM",name,"net",result["net_closed_pnl_idr"],
              "pf",result["profit_factor"],"trades",result["trades"],
              "maxdd",result["max_equity_drawdown_estimate"])
    # Do NOT promote winners selected by training. This is a diagnostic ablation.
    audit["training_only_no_validation_evaluated"] = True
    audit["holdout_untouched"] = True
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(audit, indent=2, sort_keys=True)+"\n")
    return audit


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--technical-only-no-news", action="store_true")
    args=parser.parse_args()
    if not args.technical_only_no_news:
        parser.error("Historical USD news not verified: explicit technical-only flag required")
    run_archive(args.inputs,args.output)


if __name__=="__main__":
    main()
