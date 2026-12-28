#!/usr/bin/env python3
"""Strict Dukascopy M1 bid/ask parquet -> MT5 CustomRatesUpdate CSV.

UTC bar opens are preserved. No intra-minute tick path is reconstructed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import pandas as pd

COLUMNS = (
    "bid_open", "bid_high", "bid_low", "bid_close",
    "ask_open", "ask_high", "ask_low", "ask_close",
    "bid_volume", "ask_volume",
)

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--parquet", type=Path, required=True)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--csv", type=Path, required=True)
    p.add_argument("--report", type=Path, required=True)
    p.add_argument("--year", type=int, required=True)
    a = p.parse_args()
    manifest = json.loads(a.manifest.read_text(encoding="utf-8"))
    if manifest.get("symbol") != "XAUUSD" or manifest.get("timeframe") != "M1":
        raise ValueError("Unsupported symbol/timeframe")
    if not (manifest.get("source_has_bid_ask") is True):
        raise ValueError("Missing bid/ask provenance")
    if manifest.get("parquet_sha256") != sha256(a.parquet):
        raise ValueError("Parquet SHA256 differs from original manifest")
    df = pd.read_parquet(a.parquet)
    if not isinstance(df.index, pd.DatetimeIndex) or df.index.tz is None:
        raise ValueError("UTC timestamp index required")
    idx = df.index.tz_convert("UTC")
    if len(df) == 0 or len(df) != int(manifest["rows"]):
        raise ValueError("Row-count mismatch")
    if not idx.is_monotonic_increasing or idx.has_duplicates:
        raise ValueError("Non-monotone timestamps")
    if bool((idx.year != a.year).any()) or bool((idx.second != 0).any()) or bool((idx.microsecond != 0).any()):
        raise ValueError("Outside requested year or non-M1 timestamps")
    if bool((idx.to_series().diff().dropna() < pd.Timedelta(minutes=1)).any()):
        raise ValueError("Sub-minute intervals")
    absent = set(COLUMNS).difference(df.columns)
    if absent:
        raise ValueError(f"Missing fields: {sorted(absent)}")
    if bool(df[list(COLUMNS)].isna().any().any()):
        raise ValueError("Null market prices/volume")
    for side in ("bid", "ask"):
        open_, high, low, close = (df[f"{side}_{name}"].astype(float) for name in ("open", "high", "low", "close"))
        if bool((low <= 0).any() or (high < open_).any() or (high < close).any() or (low > open_).any() or (low > close).any()):
            raise ValueError(f"Invalid {side} OHLC")
        if bool((df[f"{side}_volume"] < 0).any()):
            raise ValueError(f"Negative {side} volume")
    if bool((df.ask_open < df.bid_open).any() or (df.ask_close < df.bid_close).any()):
        raise ValueError("Negative bid/ask spread")
    out = df[["bid_open","bid_high","bid_low","bid_close","ask_open","ask_close"]].copy()
    out.index = idx.strftime("%Y.%m.%d %H:%M:%S")
    out.index.name = "utc"
    a.csv.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(a.csv, float_format="%.6f", lineterminator="\n")
    result = {
        "year": a.year, "symbol": "XAUUSD_DUKASCOPY_M1",
        "source": "Dukascopy M1 bid/ask OHLC",
        "source_parquet_sha256": manifest["parquet_sha256"],
        "rows": len(out), "csv_sha256": sha256(a.csv),
        "first_utc": str(idx[0]), "last_utc": str(idx[-1]),
        "is_real_tick_history": False,
        "tick_volume_note": "Imported MT5 M1 bars use tick_volume=1 proxy; source volume retained in verified parquet, not presented as broker tick count.",
        "missing_m1_minutes_filled": False,
    }
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"DUKASCOPY_M1_PREPARED year={a.year} rows={len(out)} source_sha256_verified=true")

if __name__ == "__main__":
    main()
