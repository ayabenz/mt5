#!/usr/bin/env python3
"""Fail-closed integrity validation for V5.7 P0 event stream, not a fill simulator."""
import argparse
import csv
import json
from collections import Counter

REQUIRED = {
    "event_seq", "tick_time_msc", "tick_time", "bar_time", "symbol",
    "kind", "direction", "phase", "origin", "setup_id", "origin_id",
    "zone_low", "zone_high", "sl", "tp1", "tp2", "bid", "ask", "spread"
}
CREATION = {"CREATED_IN_ZONE", "CREATED_AWAY", "CREATED_BEYOND_THRESHOLD"}
TERMINAL = {"SL_NO_FILL", "TP1_NO_FILL", "TP2_NO_FILL", "TIME_EXPIRY"}
STATUSES = CREATION | TERMINAL | {
    "ACTIVATED", "TOUCHED_POST_ACTIVATION", "MISSED_POST_ACTIVATION",
    "ORIGIN_LINK", "WARNING"
}
KINDS = {"MAIN", "COUNTER", "ALT", "EARLY"}

def validate(path):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not REQUIRED.issubset(set(reader.fieldnames or [])):
            raise ValueError("Missing P0 columns: " + str(sorted(REQUIRED-set(reader.fieldnames or []))))
        rows = list(reader)
    if not rows:
        raise ValueError("No P0 events produced")
    activations = {}
    by_phase = Counter()
    prev_time = -1
    last_seq = 0
    for row in rows:
        seq = int(row["event_seq"])
        stamp = int(row["tick_time_msc"])
        kind = row["kind"]
        phase = row["phase"]
        setup = row["setup_id"]
        origin = row["origin_id"]
        if seq != last_seq + 1:
            raise ValueError(f"Non-contiguous event sequence at {seq}")
        if stamp <= 0 or stamp < prev_time:
            raise ValueError(f"Non-monotonic tick time at event {seq}")
        if kind not in KINDS or phase not in STATUSES:
            raise ValueError(f"Invalid kind or phase at {seq}")
        last_seq, prev_time = seq, stamp
        by_phase[(kind, phase)] += 1
        if kind == "EARLY":
            if phase != "WARNING":
                raise ValueError("EARLY must only warn")
            continue
        if not setup:
            raise ValueError(f"Missing setup ID at event {seq}")
        if phase == "ACTIVATED":
            if setup in activations:
                raise ValueError(f"Reused setup ID {setup}")
            if kind == "ALT":
                if not origin or origin not in activations:
                    raise ValueError(f"ALT missing preexisting origin at event {seq}")
                if activations[origin]["kind"] not in ("MAIN", "COUNTER"):
                    raise ValueError("ALT origin not MAIN/COUNTER")
                if activations[origin]["direction"] != row["direction"]:
                    raise ValueError("ALT direction mismatch")
            elif origin:
                raise ValueError("Non-ALT should not have origin ID")
            activations[setup] = row
        else:
            if setup not in activations:
                raise ValueError(f"Event before activation: {seq}/{setup}")
            if activations[setup]["kind"] != kind:
                raise ValueError(f"Setup changed kind at {seq}")
            if phase == "ORIGIN_LINK":
                if kind != "ALT" or origin != activations[setup]["origin_id"]:
                    raise ValueError(f"Invalid ALT origin link at {seq}")
            if phase == "MISSED_POST_ACTIVATION" and stamp <= int(activations[setup]["tick_time_msc"]):
                raise ValueError(f"MISSED not after activation tick at {seq}")
            if phase == "TOUCHED_POST_ACTIVATION" and stamp <= int(activations[setup]["tick_time_msc"]):
                raise ValueError(f"TOUCHED not after activation tick at {seq}")
    for setup, row in activations.items():
        created = sum(
            by["setup_id"] == setup and by["phase"] in CREATION
            for by in rows
        )
        if created != 1:
            raise ValueError(f"Expected one creation classification per setup: {setup}, got {created}")
    return {
        "status": "P0_EVENT_INTEGRITY_VALIDATED_NOT_TRADE_BACKTEST",
        "events": len(rows),
        "setups": len(activations),
        "counts": {f"{k}/{p}": n for (k,p),n in sorted(by_phase.items())},
        "last_tick_time_msc": prev_time,
        "note": "No assertion of complete skipped-M5-bar replay or filled trades"
    }

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csv")
    args = parser.parse_args()
    print(json.dumps(validate(args.csv), indent=2))
