#!/usr/bin/env python3
"""Independent XAUUSD Dukascopy M1 spread distributions with MT5 signal matching.

Source is a SHA256-verified Dukascopy M1 OHLC parquet. Historical 'spread' is
ask_open - bid_open or ask_close - bid_close, not quote-level tick spread.
Signal times/MT5 spreads come from sanitized tester logs, not reconstructed EMA.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd

THRESHOLDS=(0.30,0.40,0.50,0.70)
SESSIONS=("Asia 00-07 UTC","London 07-13 UTC","New York 13-21 UTC","Other 21-24 UTC")
PERCENTILES=(0.5,0.90,0.95,0.99)

def file_sha(path:Path)->str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(2*1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def sessions(hours):
    a=np.asarray(hours,dtype=np.int16)
    return np.select([a<7,a<13,a<21],[0,1,2],default=3).astype(np.int8)

def stats(values):
    x=np.asarray(values,dtype=np.float64)
    x=x[np.isfinite(x) & (x>=0)]
    if not len(x):
        return {"n":0,"median":None,"p90":None,"p95":None,"p99":None,
                "mean":None,"max":None,
                "pass_counts":{f"{t:.2f}":0 for t in THRESHOLDS}}
    q=np.quantile(x,PERCENTILES,method="linear")
    return {"n":int(len(x)),"median":round(float(q[0]),5),
            "p90":round(float(q[1]),5),"p95":round(float(q[2]),5),
            "p99":round(float(q[3]),5),"mean":round(float(np.mean(x)),5),
            "max":round(float(np.max(x)),5),
            "pass_counts":{f"{t:.2f}":int(np.count_nonzero(x<=t+1e-9)) for t in THRESHOLDS}}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--year",type=int,choices=(2023,2024,2025,2026),required=True)
    ap.add_argument("--parquet",type=Path,required=True)
    ap.add_argument("--manifest",type=Path,required=True)
    ap.add_argument("--signals",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args()
    m=json.loads(a.manifest.read_text(encoding="utf-8-sig"))
    if m.get("symbol")!="XAUUSD" or m.get("timeframe")!="M1" or m.get("source_has_bid_ask_volume") is not True:
        raise ValueError("Source manifest provenance does not match Dukascopy XAUUSD bid/ask M1")
    if file_sha(a.parquet)!=m["parquet_sha256"]:
        raise ValueError("Source parquet SHA-256 mismatch")
    df=pd.read_parquet(a.parquet)
    if len(df)!=m["rows"] or not isinstance(df.index,pd.DatetimeIndex) or df.index.tz is None:
        raise ValueError("Dukascopy source row count or time index invalid")
    if df.index.tz_convert("UTC").year.min()!=a.year or df.index.tz_convert("UTC").year.max()!=a.year:
        raise ValueError("Unexpected source year")
    if not df.index.is_unique or not df.index.is_monotonic_increasing:
        raise ValueError("Source datetime index duplicate/unsorted")
    for col in ("bid_open","ask_open","bid_close","ask_close"):
        if col not in df or df[col].isnull().any():
            raise ValueError(f"Missing source column: {col}")
    # Exact OHLC endpoints; no approximation of intra-minute observed tick path.
    open_spread=(df["ask_open"]-df["bid_open"]).to_numpy(dtype=float)
    close_spread=(df["ask_close"]-df["bid_close"]).to_numpy(dtype=float)
    if (open_spread < -1e-7).any() or (close_spread < -1e-7).any():
        raise ValueError("Negative observed bid/ask opening or closing spreads")
    open_spread=np.maximum(open_spread,0)
    close_spread=np.maximum(close_spread,0)
    idx=df.index.tz_convert("UTC")
    session=sessions(idx.hour)
    observed={}
    for i,label in enumerate(SESSIONS):
        mask=session==i
        observed[label]={"m1_ask_minus_bid_open":stats(open_spread[mask]),
                         "m1_ask_minus_bid_close":stats(close_spread[mask])}
    observed["All sessions"]={"m1_ask_minus_bid_open":stats(open_spread),
                              "m1_ask_minus_bid_close":stats(close_spread)}
    signals=list(csv.DictReader(a.signals.open("r",encoding="utf-8-sig",newline="")))
    if not signals:
        raise ValueError("No raw-signal timestamps from MT5 tester")
    frames=pd.DataFrame(signals)
    if not {"timestamp_utc","side","mt5_simulated_spread"}.issubset(frames):
        raise ValueError("Signal CSV fields missing")
    frames["timestamp_utc"]=pd.to_datetime(frames["timestamp_utc"],format="%Y.%m.%d %H:%M",utc=True,errors="raise")
    frames["mt5_simulated_spread"]=pd.to_numeric(frames["mt5_simulated_spread"],errors="raise")
    flags=("pass_030","pass_040","pass_050","pass_070")
    if not set(flags).issubset(frames):
        raise ValueError("Missing MT5 native strict comparison results")
    for key in flags:
        frames[key]=pd.to_numeric(frames[key],errors="raise").astype(np.int8)
        if not frames[key].isin([0,1]).all():
            raise ValueError(f"Invalid MT5 threshold boolean {key}")
    for a_key,b_key in zip(flags,flags[1:]):
        if (frames[a_key]>frames[b_key]).any():
            raise ValueError("Monotone MT5 threshold indicator invariant failed")
    if not frames["side"].isin(["BUY","SELL"]).all() or not frames["timestamp_utc"].dt.year.eq(a.year).all():
        raise ValueError("Invalid signal direction/year")
    if frames.duplicated(subset=("timestamp_utc","side")).any():
        raise ValueError("Duplicated tester signal event")
    lookup=df[["bid_open","ask_open","bid_close","ask_close"]].copy()
    lookup.index=idx
    matched=lookup.reindex(pd.DatetimeIndex(frames["timestamp_utc"]))
    missing=int(matched["bid_open"].isna().sum())
    if missing>max(2,int(np.ceil(0.002*len(frames)))):
        raise ValueError(f"Too many unmatched MT5 timestamps: {missing}/{len(frames)}; no silent timezone coercion")
    # Never time-shift or forward-fill missing historical source quotations.
    # NaN source values are excluded from source quantiles, MT5 samples retained.
    frames["hist_open_spread"]=np.maximum((matched["ask_open"]-matched["bid_open"]).to_numpy(dtype=float),0)
    frames["hist_close_spread"]=np.maximum((matched["ask_close"]-matched["bid_close"]).to_numpy(dtype=float),0)
    frames["session_id"]=sessions(frames["timestamp_utc"].dt.hour)
    simulated=frames["mt5_simulated_spread"].to_numpy(dtype=float)
    if not np.isfinite(simulated).all() or (simulated<0).any():
        raise ValueError("Invalid MT5 captured quote spread")
    def native_threshold_counts(subset):
        return {f"{t:.2f}":int(subset[col].sum())
                for t,col in zip(THRESHOLDS,("pass_030","pass_040","pass_050","pass_070"))}
    candidate={}
    for i,label in enumerate(SESSIONS):
        subset=frames.loc[frames["session_id"]==i]
        candidate[label]={"count":len(subset),"raw_buy":int((subset["side"]=="BUY").sum()),
                          "raw_sell":int((subset["side"]=="SELL").sum()),
                          "mt5_simulated_quote":stats(subset["mt5_simulated_spread"]),
                          "mt5_strict_native_pass_counts":native_threshold_counts(subset),
                          "dukascopy_same_m1_open":stats(subset["hist_open_spread"]),
                          "dukascopy_same_m1_close":stats(subset["hist_close_spread"])}
    candidate["All sessions"]={"count":len(frames),
        "raw_buy":int((frames["side"]=="BUY").sum()),"raw_sell":int((frames["side"]=="SELL").sum()),
        "mt5_simulated_quote":stats(frames["mt5_simulated_spread"]),
        "mt5_strict_native_pass_counts":native_threshold_counts(frames),
        "dukascopy_same_m1_open":stats(frames["hist_open_spread"]),
        "dukascopy_same_m1_close":stats(frames["hist_close_spread"])}
    differences=np.abs(frames["mt5_simulated_spread"]-frames["hist_close_spread"])
    result={
        "schema_version":1,"year":a.year,"symbol":"XAUUSD_DUKASCOPY_M1",
        "source_parquet_sha256":m["parquet_sha256"],"m1_observations":len(df),
        "mt5_signal_events":len(frames),"matched_to_exact_m1_start":len(frames)-missing,"unmatched_m1_signal_events":missing,
        "units":"USD per troy ounce, not percentages",
        "timebase":"UTC imported custom symbol; match exact first-tick new-M5 time to M1 timestamp",
        "session_boundaries":"nonoverlapping fixed UTC: Asia 00-07, London 07-13, New York 13-21, Other 21-24 (not DST adjusted)",
        "observed_duka_m1_spread":observed,"raw_candidate_spread":candidate,
        "mt5_simulated_vs_source_m1_close":{
           "absolute_difference":stats(differences),
           "fraction_equal_within_0_0101":round(float(np.mean(differences<=0.0101)),6)
        },
        "thresholds":list(THRESHOLDS),
        "limitations":[
          "Sparse M1 source gaps are counted, never filled or assigned fabricated Bid/Ask quotes.",
          "Dukascopy source M1 bid/ask OHLC endpoints are not observed raw ticks.",
          "MT5 quote spread sampled on first simulated tick of each new M5 candle, not all simulated ticks.",
          "No inference from raw candidate pass counts to fully executed trades or profitability.",
          "Sample session partitions are fixed UTC, not daylight-saving-adjusted exchange hours.",
          "Backtest History Quality 0% in earlier reports: diagnostic-only."
        ]
    }
    a.output.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(a.output.with_suffix(".npz"),
        historical_open=open_spread.astype(np.float64),
        historical_close=close_spread.astype(np.float64),
        historical_session=session,
        signal_hist_open=frames["hist_open_spread"].to_numpy(dtype=np.float64),
        signal_hist_close=frames["hist_close_spread"].to_numpy(dtype=np.float32),
        signal_mt5_quote=frames["mt5_simulated_spread"].to_numpy(dtype=np.float32),
        signal_session=frames["session_id"].to_numpy(dtype=np.int8),
        signal_pass_030=frames["pass_030"].to_numpy(dtype=np.int8),
        signal_pass_040=frames["pass_040"].to_numpy(dtype=np.int8),
        signal_pass_050=frames["pass_050"].to_numpy(dtype=np.int8),
        signal_pass_070=frames["pass_070"].to_numpy(dtype=np.int8))
    a.output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(f"DUKA_SPREAD_HIST_VERIFIED year={a.year} m1={len(df)} candidate={len(frames)} exact_matching=true",flush=True)
    print(f"DUKA_SPREAD_SIMULATED_DIFFERENCE year={a.year} median={result['mt5_simulated_vs_source_m1_close']['absolute_difference']['median']} fraction_within_point={result['mt5_simulated_vs_source_m1_close']['fraction_equal_within_0_0101']}",flush=True)

if __name__=="__main__":
    main()
