#!/usr/bin/env python3
"""Deterministic, TRAINING-ONLY selection of simulated trades for tick replay.

The selection rule is deliberately frozen (earliest 3 distinct UTC dates with
at least one SAME-DAY closed trade in V3 baseline). No profit-based selection.
"""
import argparse
import json
from pathlib import Path
import pandas as pd

TRAIN_FROM = pd.Timestamp("2023-01-01", tz="UTC")
TRAIN_TO = pd.Timestamp("2025-05-01", tz="UTC")


def select(ledger, count=3):
    chosen = []
    dates = set()
    for t in sorted(ledger, key=lambda e: (e["entry"], e["exit"])):
        start, finish = pd.Timestamp(t["entry"]), pd.Timestamp(t["exit"])
        if not (TRAIN_FROM <= start <= finish < TRAIN_TO):
            raise ValueError("Found trade outside training or with inverted timestamps")
        if start.date() != finish.date():
            continue
        d = start.date().isoformat()
        if d in dates:
            continue
        dates.add(d)
        chosen.append(t)
        if len(chosen) == count:
            break
    if not chosen:
        raise ValueError("No same-day V3 training trades to replay")
    return chosen


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ledger", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    obj = json.loads(a.ledger.read_text())
    if obj.get("training_start") != "2023-01-01" or obj.get("training_end_exclusive") != "2025-05-01":
        raise ValueError("Unexpected training bounds")
    trades = select(obj["arms"]["baseline"]["trade_ledger"])
    report = {
        "selection_policy":"first_three_distinct_utc_days_with_same_day_closed_baseline_trades",
        "training_only":True, "no_validation_or_holdout":True,
        "samples":[{"trade":t, "day":t["entry"][:10]} for t in trades]
    }
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print("SELECTED_TRAINING_TRADE_DAYS", [t["day"] for t in report["samples"]])


if __name__ == "__main__":
    main()
