#!/usr/bin/env python3
"""Convert HistData XAUUSD tick source to UTC-labeled MT5 import staging CSV.

This is a staging format, NOT direct MT5 tick database import. Never edits source.
Source declared fixed EST UTC-05:00; ambiguous/nonmonotonic time must fail closed.
"""
import argparse
import csv
import datetime as dt
import gzip
import hashlib
import json
import re
import zipfile
from pathlib import Path

ROW = re.compile(r"^(\d{8}) (\d{9}),(\d+(?:\.\d+)?),(\d+(?:\.\d+)?),(\d+(?:\.\d+)?)$")
UTC_SHIFT = dt.timedelta(hours=5)


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def convert(archive, manifest_file, month, output, report, october_overlap=False):
    if not re.fullmatch(r"202[3-6](0[1-9]|1[0-2])", month):
        raise ValueError("Invalid month")
    m = json.loads(manifest_file.read_text("utf-8"))
    if m.get("month") != month or sha256(archive) != m.get("sha256"):
        raise ValueError("Source monthly ZIP does not match original SHA256 manifest")
    octobers = {"202310", "202410", "202510"}
    if october_overlap and month not in octobers:
        raise ValueError("Overlap normalization enabled only for 202310, 202410 and 202510")
    if month in octobers and not october_overlap:
        raise ValueError("October source has ambiguous backward clock step; explicit --october-overlap required")
    output.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    rollbacks = []
    source_previous = None
    current_offset_hours = 4 if october_overlap else 5
    previous = None
    first = last = None
    # Source files contain an observed autumn clock rollback despite the fixed EST
    # provider documentation. Never silently reinterpret or sort these records.
    with zipfile.ZipFile(archive) as z:
        csv_members = [x for x in z.infolist() if x.filename.lower().endswith(".csv")]
        if len(csv_members) != 1:
            raise ValueError("Expected exactly one source CSV")
        with z.open(csv_members[0]) as source, gzip.open(output, "wt", encoding="utf-8", newline="") as dest:
            writer = csv.writer(dest)
            writer.writerow(["utc_timestamp_msc", "bid", "ask", "source_volume"])
            for line in source:
                raw = line.decode("ascii").strip()
                if not raw:
                    continue
                match = ROW.fullmatch(raw)
                if match is None:
                    raise ValueError(f"Invalid original row at {count+1}")
                date, time, bid_text, ask_text, volume_text = match.groups()
                if not date.startswith(month):
                    raise ValueError(f"Source month mismatch at row {count+1}")
                naive = dt.datetime.strptime(date + time, "%Y%m%d%H%M%S%f")
                if source_previous is not None and naive < source_previous:
                    rollback = (source_previous - naive).total_seconds()
                    expected = (
                        october_overlap and not rollbacks and naive.month == 10
                        and naive.weekday() == 6 and naive.day >= 25
                        and source_previous.date() == naive.date()
                        and source_previous.hour == 19 and source_previous.minute == 59
                        and naive.hour == 19 and naive.minute == 0
                        and 3500 <= rollback <= 3600
                    )
                    if not expected:
                        raise ValueError(f"Unexpected timestamp rollback at row {count+1}")
                    rollbacks.append({
                        "row": count + 1,
                        "before": source_previous.isoformat(timespec="milliseconds"),
                        "after": naive.isoformat(timespec="milliseconds"),
                        "backward_seconds": rollback,
                        "offset_before_hours": current_offset_hours,
                        "offset_after_hours": 5,
                    })
                    current_offset_hours = 5
                utc = naive + dt.timedelta(hours=current_offset_hours)
                if previous is not None and utc < previous:
                    raise ValueError(
                        f"Ambiguous/regressing source timestamps at row {count+1}; "
                        "timezone provenance must be investigated before conversion"
                    )
                if not (0 < float(bid_text) <= float(ask_text)):
                    raise ValueError(f"Invalid Bid/Ask at row {count+1}")
                timestamp = utc.strftime("%Y.%m.%d %H:%M:%S.%f")[:23]
                writer.writerow([timestamp, bid_text, ask_text, volume_text])
                first = first or timestamp
                last = timestamp
                previous = utc
                source_previous = naive
                count += 1
    if count == 0:
        raise ValueError("Source contains no ticks")
    if october_overlap and len(rollbacks) != 1:
        raise ValueError("Expected exactly one documented October clock rollback")
    result = {
        "status": "utc_staging_generated_not_imported",
        "source": "HistData.com",
        "symbol": "XAUUSD_HISTDATA",
        "source_month": month,
        "source_timezone_assumption": (
            "PROVISIONAL observed-rollback mapping: +4h before October clock rollback, +5h after"
            if october_overlap else "fixed EST UTC-05:00 according to HistData documentation"
        ),
        "offset_hours_to_utc": "4-before/5-after" if october_overlap else 5,
        "observed_clock_rollbacks": rollbacks,
        "time_mapping_confidence": "provisional_not_broker_verified" if october_overlap else "provider_documented",
        "requires_cross_month_boundary_review": october_overlap,
        "source_zip_sha256": m["sha256"],
        "output_filename": output.name,
        "output_sha256": sha256(output),
        "output_bytes": output.stat().st_size,
        "ticks": count,
        "first_utc": first,
        "last_utc": last,
        "timezone_discrepancy_october_unresolved": True,
        "imported_to_mt5": False,
        "whole_history_complete": False,
        "original_source_modified": False,
    }
    report.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(
        f"Staged month={month} rows={count} first_utc={first} last_utc={last} "
        f"compressed_bytes={result['output_bytes']}; not imported"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--month", default="202301")
    parser.add_argument("--october-overlap", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    a = parser.parse_args()
    convert(a.zip, a.manifest, a.month, a.output, a.report, a.october_overlap)
