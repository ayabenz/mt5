#!/usr/bin/env python3
"""Full CSV audit of an already-downloaded HistData XAUUSD monthly ZIP.

Never claims broker-specific tick coverage. Audit files are metadata only.
"""
import argparse
import collections
import datetime as dt
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

ROW = re.compile(rb"^(\d{8}) (\d{9}),(\d+(?:\.\d+)?),(\d+(?:\.\d+)?),(\d+(?:\.\d+)?)$")
MONTH = re.compile(r"^202[3-6](0[1-9]|1[0-2])$")


def audit(zip_path: Path, manifest_path: Path, output_path: Path, month: str):
    if not MONTH.fullmatch(month):
        raise ValueError("Month must be 202301 to 202612")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = manifest.get("sha256", "")
    if manifest.get("month") != month or not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("Manifest month or SHA256 invalid")
    digest = hashlib.sha256()
    with zip_path.open("rb") as fp:
        for buf in iter(lambda: fp.read(1024 * 1024), b""):
            digest.update(buf)
    if digest.hexdigest() != expected:
        raise ValueError("Downloaded ZIP SHA256 mismatch")
    rows, bad, reversed_timestamps, duplicates, spread_crossed = 0, 0, 0, 0, 0
    minimum, maximum, previous = None, None, None
    min_bid, max_bid, min_ask, max_ask = None, None, None, None
    day_counts = collections.Counter()
    examples = []
    timestamp_regression_examples = []
    suspected_clock_overlaps = 0
    unclassified_regressions = 0
    with zipfile.ZipFile(zip_path) as z:
        members = [i for i in z.infolist() if i.filename.lower().endswith(".csv")]
        if len(members) != 1:
            raise ValueError("Expected exactly one tick CSV member")
        member = members[0]
        if member.file_size > 4 * 1024**3 or member.file_size == 0 or ".." in Path(member.filename).parts:
            raise ValueError("Invalid CSV size or path")
        with z.open(member, "r") as stream:
            for raw in stream:
                raw = raw.rstrip(b"\r\n")
                if not raw:
                    continue
                rows += 1
                m = ROW.fullmatch(raw) if len(raw) <= 160 else None
                if m is None:
                    bad += 1
                    if len(examples) < 3:
                        examples.append({"row": rows, "issue": "invalid_format"})
                    continue
                date, millis, bidb, askb, volume = m.groups()
                date_str = date.decode("ascii")
                millis_str = millis.decode("ascii")
                if not date_str.startswith(month):
                    bad += 1
                    if len(examples) < 3:
                        examples.append({"row": rows, "issue": "wrong_month"})
                    continue
                try:
                    dt.datetime.strptime(date_str + millis_str[:6], "%Y%m%d%H%M%S")
                    if int(millis_str[6:]) > 999:
                        raise ValueError("millisecond out of range")
                    bid = float(bidb)
                    ask = float(askb)
                except ValueError:
                    bad += 1
                    if len(examples) < 3:
                        examples.append({"row": rows, "issue": "invalid_timestamp_or_price"})
                    continue
                if not (0 < bid < 1e7 and 0 < ask < 1e7 and ask >= bid):
                    spread_crossed += 1
                key = date + millis
                if previous is not None:
                    if key < previous:
                        reversed_timestamps += 1
                        prior = previous.decode("ascii")
                        current = key.decode("ascii")
                        prior_dt = dt.datetime.strptime(prior, "%Y%m%d%H%M%S%f")
                        current_dt = dt.datetime.strptime(current, "%Y%m%d%H%M%S%f")
                        rollback_ms = int((prior_dt - current_dt).total_seconds() * 1000)
                        last_sunday_oct = (
                            prior_dt.month == 10 and prior_dt.weekday() == 6
                            and prior_dt.day >= 25 and prior_dt.date() == current_dt.date()
                        )
                        plausible_clock_overlap = (
                            last_sunday_oct and prior_dt.hour == 19
                            and prior_dt.minute == 59 and current_dt.hour == 19
                            and current_dt.minute == 0
                            and 3_500_000 <= rollback_ms <= 3_600_000
                        )
                        if plausible_clock_overlap:
                            suspected_clock_overlaps += 1
                        else:
                            unclassified_regressions += 1
                        if len(timestamp_regression_examples) < 5:
                            timestamp_regression_examples.append({
                                "row": rows,
                                "previous_timestamp": prior,
                                "current_timestamp": current,
                                "backward_milliseconds": rollback_ms,
                                "classification": (
                                    "suspected_dst_clock_overlap"
                                    if plausible_clock_overlap else "unclassified_regression"
                                ),
                            })
                    elif key == previous:
                        duplicates += 1
                previous = key
                minimum = key if minimum is None or key < minimum else minimum
                maximum = key if maximum is None or key > maximum else maximum
                day_counts[date_str] += 1
                min_bid = bid if min_bid is None or bid < min_bid else min_bid
                max_bid = bid if max_bid is None or bid > max_bid else max_bid
                min_ask = ask if min_ask is None or ask < min_ask else min_ask
                max_ask = ask if max_ask is None or ask > max_ask else max_ask
    # Missing weekdays are observations only: holidays, shutdowns, timezone and outages may explain them.
    start = dt.datetime.strptime(month, "%Y%m").date()
    last = (start.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
    weekdays = [(start + dt.timedelta(days=i)).strftime("%Y%m%d") for i in range((last - start).days + 1)
                if (start + dt.timedelta(days=i)).weekday() < 5]
    missing_weekdays = [d for d in weekdays if d not in day_counts]
    if rows > 0 and not (bad or spread_crossed or unclassified_regressions):
        status = "structurally_valid_with_clock_overlap" if suspected_clock_overlaps else "structurally_valid"
    else:
        status = "needs_review"
    report = {
        "source": "HistData.com", "symbol": "XAUUSD", "month": month,
        "format": "Generic ASCII Tick", "timezone": "EST fixed UTC-05 (verify with provider)",
        "status": status, "zip_sha256_verified": True, "source_sha256": expected,
        "zip_size_bytes": zip_path.stat().st_size, "csv_size_bytes": member.file_size,
        "rows": rows, "rows_invalid": bad, "timestamp_regressions": reversed_timestamps,
        "equal_adjacent_timestamps": duplicates, "crossed_or_invalid_spreads": spread_crossed,
        "suspected_dst_clock_overlaps": suspected_clock_overlaps,
        "unclassified_timestamp_regressions": unclassified_regressions,
        "first_timestamp": minimum.decode("ascii") if minimum else None,
        "last_timestamp": maximum.decode("ascii") if maximum else None,
        "days_with_ticks": len(day_counts), "weekday_count": len(weekdays),
        "weekdays_without_ticks": missing_weekdays,
        "min_bid": min_bid, "max_bid": max_bid, "min_ask": min_ask, "max_ask": max_ask,
        "coverage_complete": False, "hfm_equivalent": False,
        "audit_warning": "Structural validation only. Suspected DST overlaps remain ambiguous until provider timezone provenance is confirmed; original rows are unchanged. Market sessions and missing intraday ticks not independently established.",
        "examples": examples,
        "timestamp_regression_examples": timestamp_regression_examples,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"HistData audit {month}: status={status}; rows={rows}; bad={bad}; "
          f"regressions={reversed_timestamps}; spreads={spread_crossed}; "
          f"tick_days={len(day_counts)}; missing_weekdays={len(missing_weekdays)}")
    if status not in ("structurally_valid", "structurally_valid_with_clock_overlap"):
        raise ValueError(f"HistData data quality issues found: {month}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--month", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    audit(Path(args.zip), Path(args.manifest), Path(args.output), args.month)
