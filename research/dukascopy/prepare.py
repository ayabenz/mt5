#!/usr/bin/env python3
"""Validate and compact Dukascopy m1 bid/ask candles; timestamps are UTC bar opens."""
import argparse
import hashlib
import json
from pathlib import Path
import pandas as pd

def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def read_side(path, side, start, end):
    raw = pd.read_csv(path)
    expected = {"timestamp", "open", "high", "low", "close", "volume"}
    if not expected.issubset(raw.columns):
        raise ValueError(f"{side} columns absent: {expected - set(raw.columns)}")
    if raw.empty:
        raise ValueError(f"{side} empty")
    ts = pd.to_datetime(raw["timestamp"], unit="ms", utc=True)
    if not ts.is_monotonic_increasing or ts.duplicated().any():
        raise ValueError(f"{side} timestamps not strictly increasing")
    if (ts < start).any() or (ts >= end).any():
        raise ValueError(f"{side} outside expected UTC interval")
    values = raw[["open", "high", "low", "close", "volume"]].astype(float)
    if values.isna().any().any() or (values[["open", "high", "low", "close"]] <= 0).any().any() or (values["volume"] < 0).any():
        raise ValueError(f"{side} invalid OHLC")
    if ((values["high"] < values[["open", "close", "low"]].max(axis=1)) |
        (values["low"] > values[["open", "close", "high"]].min(axis=1))).any():
        raise ValueError(f"{side} inconsistent OHLC")
    values.columns = [f"{side}_{c}" for c in values]
    values.index = pd.DatetimeIndex(ts)
    return values

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--bid", required=True, type=Path)
    p.add_argument("--ask", required=True, type=Path)
    p.add_argument("--start", required=True)
    p.add_argument("--end", required=True)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--report", required=True, type=Path)
    a = p.parse_args()
    start, end = pd.Timestamp(a.start, tz="UTC"), pd.Timestamp(a.end, tz="UTC")
    if not start < end:
        raise ValueError("Invalid interval")
    bid = read_side(a.bid, "bid", start, end)
    ask = read_side(a.ask, "ask", start, end)
    # Never fabricate the missing side. Preserve mismatch timestamps and reject
    # suspiciously incomplete sources rather than silently combining them.
    bid_only = bid.index.difference(ask.index)
    ask_only = ask.index.difference(bid.index)
    unmatched = len(bid_only) + len(ask_only)
    if unmatched > 10 or unmatched / max(len(bid), len(ask)) > 0.0001:
        raise ValueError(f"Excessive bid/ask grid mismatch bid-only={len(bid_only)}, ask-only={len(ask_only)}")
    common = bid.index.intersection(ask.index)
    if len(common) < 1000:
        raise ValueError("Insufficient matched bid/ask candles")
    out = pd.concat([bid.loc[common], ask.loc[common]], axis=1)
    if (out["ask_close"] < out["bid_close"]).any() or (out["ask_open"] < out["bid_open"]).any():
        raise ValueError("Crossed spread")
    if out.index.to_series().diff().dropna().lt(pd.Timedelta(minutes=1)).any():
        raise ValueError("Duplicate or subminute source")
    a.output.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(a.output, compression="zstd")
    report = {
        "source": "Dukascopy via pinned dukascopy-node",
        "symbol": "XAUUSD", "timeframe": "M1", "utc_start": a.start, "utc_end_exclusive": a.end,
        "rows": len(out), "bid_source_rows": len(bid), "ask_source_rows": len(ask),
        "bid_only_minutes": [str(x) for x in bid_only],
        "ask_only_minutes": [str(x) for x in ask_only],
        "unmatched_minutes_excluded": unmatched,
        "matching_rule": "timestamp intersection only; unmatched minutes explicitly excluded, never synthesized",
        "first_utc": out.index[0].isoformat(),
        "last_utc": out.index[-1].isoformat(),
        "bid_source_sha256": digest(a.bid), "ask_source_sha256": digest(a.ask),
        "parquet_sha256": digest(a.output), "parquet_bytes": a.output.stat().st_size,
        "source_has_bid_ask": True, "source_has_bid_ask_volume": True,
        "volume_unit": "dukascopy-node default millions", "full_tick_execution": False,
        "market_closures_and_unobserved_m1_intervals_not_filled": True,
    }
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print("DUKASCOPY_VALIDATED", json.dumps(report, sort_keys=True))

if __name__ == "__main__":
    main()
