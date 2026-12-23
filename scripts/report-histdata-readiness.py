#!/usr/bin/env python3
"""Read-only evidence-based readiness report for the archived HistData MT5 feed."""
import argparse
import datetime as dt
import json
import re
from pathlib import Path

CLOCK_UNRESOLVED = {"202310", "202410", "202510"}
BOUNDED_CORRECTED = set(f"2026{i:02d}" for i in range(6, 12))
START, END = (2023, 1), (2026, 11)

def months():
    y, m = START
    while (y, m) <= END:
        yield f"{y}{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)

def load(path):
    if not path.is_file():
        return None
    return json.loads(path.read_text("utf-8-sig"))

def build(directory, output):
    state=load(directory / "state.json")
    if not state or state.get("symbol")!="XAUUSD_HISTDATA":
        raise ValueError("Verified native custom-symbol checkpoint metadata missing or invalid")
    if not re.fullmatch(r"[0-9a-f]{64}",str(state.get("snapshot_sha256",""))):
        raise ValueError("Native snapshot SHA256 missing")
    included=state.get("imported_months")
    expected=list(months())
    if not isinstance(included,list) or len(included)!=len(set(included)) or any(x not in expected for x in included):
        raise ValueError("Malformed imported_months checkpoint")
    if state.get("last_month")!=included[-1]:
        raise ValueError("Final imported month does not match checkpoint ordering")
    rows=[]
    for ym in expected:
        source=load(directory / "ticks" / ym[:4] / ym / "manifest.json")
        audit=load(directory / "ticks" / ym[:4] / ym / "audit.json")
        present=ym in included
        status="imported_in_native_snapshot" if present else "not_in_native_snapshot"
        if ym in CLOCK_UNRESOLVED and not present:
            status="quarantined_unresolved_timezone"
        if source is None or audit is None:
            status="archive_or_audit_metadata_missing"
        elif source.get("month")!=ym or audit.get("month")!=ym or source.get("sha256")!=audit.get("source_sha256") or not audit.get("zip_sha256_verified"):
            status="archive_or_audit_manifest_mismatch"
        observations={
            "month":ym, "native_status":status,
            "source_rows":audit.get("rows") if audit else None,
            "source_audit_status":audit.get("status") if audit else None,
            "source_timestamp_regressions":audit.get("timestamp_regressions") if audit else None,
            "days_with_ticks":audit.get("days_with_ticks") if audit else None,
            "weekdays_without_ticks":audit.get("weekdays_without_ticks") if audit else None,
            "clock_overlap_flag":ym in CLOCK_UNRESOLVED,
            "bounded_timestamp_correction":ym in BOUNDED_CORRECTED and present,
            "historical_october_exact_duplicate_hour_dedup":ym in CLOCK_UNRESOLVED and present,
        }
        rows.append(observations)
    uncovered=[r["month"] for r in rows if r["native_status"]!="imported_in_native_snapshot"]
    missing_audits=[r["month"] for r in rows if r["native_status"]=="archive_or_audit_metadata_missing"]
    unverified=[r["month"] for r in rows if r["native_status"]=="archive_or_audit_manifest_mismatch"]
    nov=next(r for r in rows if r["month"]=="202611")
    result={
        "generated_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
        "source":"HistData.com",
        "mt5_symbol":"XAUUSD_HISTDATA",
        "state_checkpoint_month":state["last_month"],
        "snapshot_sha256":state["snapshot_sha256"],
        "source_months":len(expected),
        "native_imported_months":len(included),
        "missing_or_quarantined_months":uncovered,
        "missing_source_audits":missing_audits,
        "mismatched_source_audits":unverified,
        "historical_october_replay_corrections_in_native":sum(m in included for m in CLOCK_UNRESOLVED),
        "june_nov_2026_timestamps_normalized":True,
        "normalization_caveat":"Jun-Nov 2026 tick timestamps adjusted by at most 1000ms to enforce order. Backtest execution timing is not raw-feed precise.",
        "november_2026_warning":"Last known source tick is November 13, 2026: month incomplete for a full-month validation.",
        "november_2026_days_with_ticks":nov.get("days_with_ticks"),
        "approved_for_entire_period_backtest":False,
        "reason":"Missing months or original provider timezone mismatch remain possible; November 2026 truncated; source spread/execution comparability not independently certified.",
        "notes":"Native state checkpoint is verified by original importer pipeline. This report checks metadata, not the entire native ZIP or each row again.",
        "months":rows,
    }
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(f"HistData readiness: native_imported={len(included)}/{len(expected)}, missing={uncovered}, missing_metadata={missing_audits}, mismatch={unverified}")
    if len(included)<44 or len(included)>47 or any(m not in CLOCK_UNRESOLVED for m in uncovered) or len(included)+len(uncovered)!=47:
        raise ValueError("Expected checkpoint between 44 and 47 months; only exact-repeat October months may be pending")
    if missing_audits or unverified:
        raise ValueError("Some source month metadata cannot be verified")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    build(a.input,a.output)
