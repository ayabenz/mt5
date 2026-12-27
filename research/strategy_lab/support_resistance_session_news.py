"""Causal breakout session + high-impact USD news gate.

Sessions are local civil-time windows, converted via IANA zoneinfo, including DST.
USD news is fail-closed: no verified event calendar coverage => no cleared events.
Session-only counts are diagnostics, NEVER labelled news-safe or tradable.
No profit/order simulation; validation and holdout remain untouched.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
from support_resistance import build
from support_resistance_breakout import START, END
from support_resistance_breakout_count import count_events, json_numpy_scalar
from support_resistance_first_passage import window_distances, first_passage

SESSIONS={
    "Asia":("Asia/Tokyo",9,18),
    "Europe":("Europe/London",8,17),
    "America":("America/New_York",8,17),
}
PRE_MINUTES=30
POST_MINUTES=60
HORIZON=60
TARGET=1.5
ADVERSE=1.0

def utc_time(text):
    t=pd.Timestamp(text)
    if t.tzinfo is None:
        raise ValueError("UTC timestamp must have explicit timezone")
    return t.tz_convert("UTC")

def sessions_at(instant):
    ts=utc_time(instant)
    labels=[]
    for name,(zone,start,end) in SESSIONS.items():
        local=ts.tz_convert(ZoneInfo(zone))
        if start<=local.hour<end and local.weekday()<5:
            labels.append(name)
    return labels

def load_news(path):
    """Strict, auditable calendar JSON: exact full-coverage range, official source.
    Expected event objects: timestamp_utc, currency, impact, title.
    Dataset must contain ALL scheduled event records, not only filtered highs;
    an explicit full coverage certificate is required.
    """
    if path is None:
        return None
    p=Path(path)
    content=p.read_bytes()
    data=json.loads(content)
    if not isinstance(data,dict) or not isinstance(data.get("events"),list):
        raise ValueError("News calendar must contain events array")
    if data.get("coverage_certified") is not True:
        raise ValueError("News coverage not certified")
    if not isinstance(data.get("source"),str) or len(data["source"])<8:
        raise ValueError("News dataset provenance missing")
    start=utc_time(data["coverage_start_utc"])
    end=utc_time(data["coverage_end_utc"])
    if start>=end:
        raise ValueError("Invalid news coverage interval")
    events=[]
    for item in data["events"]:
        if not isinstance(item,dict) or any(x not in item for x in (
            "timestamp_utc","currency","impact","title")):
            raise ValueError("Malformed calendar event")
        t=utc_time(item["timestamp_utc"])
        currency=str(item["currency"]).upper()
        impact=str(item["impact"]).upper()
        if currency=="USD" and impact=="HIGH":
            if not isinstance(item["title"],str) or not item["title"].strip():
                raise ValueError("Missing high-impact event title")
            if not start<=t<end:
                raise ValueError("Event outside certified calendar coverage")
            events.append(t)
    events=sorted(set(events))
    return {"start":start,"end":end,"events":events,
            "sha256":hashlib.sha256(content).hexdigest(),
            "source":data["source"],"event_count":len(events)}

def news_status(instant, calendar):
    t=utc_time(instant)
    if calendar is None:return "unknown"
    # Coverage of the *entire* blocked window must be complete.
    pre=pd.Timedelta(minutes=PRE_MINUTES)
    post=pd.Timedelta(minutes=POST_MINUTES)
    if t-post<calendar["start"] or t+pre>=calendar["end"]:
        return "unknown"
    return "blocked" if any(
        event-pre<=t<=event+post for event in calendar["events"]) else "clear"

def observation(market,m,events,calendar):
    bar=m.set_index("decision",verify_integrity=True)
    rows=[]
    for event in events:
        clock=utc_time(event["breakout_time"])
        matched=sessions_at(clock)
        status=news_status(clock,calendar)
        r=bar.loc[clock]
        d=1 if event["side"].startswith("BUY") else -1
        distance=window_distances(market,clock,float(r.bid_close),
                                  float(r.atr14),d,HORIZON)
        result=None if distance is None else first_passage(
            *distance,TARGET,ADVERSE)["outcome"]
        rows.append({
            "breakout_time":event["breakout_time"],
            "direction":"BUY" if d==1 else "SELL",
            "sessions":matched,"news_status":status,
            "session_eligible":bool(matched),
            "news_clear_and_session_eligible":bool(matched) and status=="clear",
            "first_passage":result})
    return rows

def stats(rows):
    outcome=[r["first_passage"] for r in rows if r["first_passage"] is not None]
    favorable=outcome.count("favorable_first")
    adverse=outcome.count("adverse_first")
    decisive=favorable+adverse
    return {"events":len(rows),"complete":len(outcome),
            "excluded_incomplete":len(rows)-len(outcome),
            "favorable_first":favorable,"adverse_first":adverse,
            "ambiguous_same_m1":outcome.count("ambiguous_same_m1"),
            "neither":outcome.count("neither"),
            "favorable_pct_decisive":round(100*favorable/decisive,2) if decisive else None}

def summarize(rows):
    groups={"all":rows,"session_any":[r for r in rows if r["session_eligible"]],
            "session_none":[r for r in rows if not r["session_eligible"]],
            "news_clear_session":[r for r in rows if r["news_clear_and_session_eligible"]],
            "news_blocked_session":[r for r in rows if r["session_eligible"] and r["news_status"]=="blocked"],
            "news_unknown_session":[r for r in rows if r["session_eligible"] and r["news_status"]=="unknown"]}
    for session in SESSIONS:
        groups["session_"+session]=[r for r in rows if session in r["sessions"]]
    out={k:stats(v) for k,v in groups.items()}
    if out["all"]["events"]!=out["session_any"]["events"]+out["session_none"]["events"]:
        raise AssertionError("Session partition mismatch")
    if out["session_any"]["events"]!=sum(
        out[k]["events"] for k in ("news_clear_session","news_blocked_session","news_unknown_session")):
        raise AssertionError("News status partition mismatch")
    return out

def json_safe(value):
    if isinstance(value,pd.Timestamp):
        return value.isoformat()
    return json_numpy_scalar(value)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--news-json",default=None)
    args=parser.parse_args()
    calendar=load_news(args.news_json)
    paths=[Path("input")/f"{year}.parquet" for year in (2023,2024,2025)]
    market=pd.concat([pd.read_parquet(p) for p in paths]).sort_index()
    market=market.loc[(market.index>=START)&(market.index<END)]
    if len(market)<500000 or market.index.has_duplicates or market.index.tz is None:
        raise ValueError("Invalid training data")
    _,m=build(market,return_context=True)
    events=count_events(m)
    if len(events)!=2477:
        raise ValueError("Frozen breakout baseline changed")
    rows=observation(market,m,events,calendar)
    metrics=summarize(rows)
    if calendar is None and metrics["news_clear_session"]["events"]!=0:
        raise AssertionError("News gate must be fail closed")
    report={
        "symbol":"XAUUSD","training_only":True,
        "validation_evaluated":False,"holdout_evaluated":False,
        "no_profit_or_trading_simulation":True,
        "news_dataset_supplied_with_declared_coverage":calendar is not None,
        "calendar_provenance_independently_verified":False,
        "calendar_coverage_definition":"successful monthly upstream responses with strict schema validation; not independent provider completeness proof",
        "news_filter_fail_closed":True,
        "news_status_note":"unknown is NOT news-safe. No news dataset => zero news-cleared events.",
        "news_calendar":calendar,
        "news_buffer_minutes":{"before":PRE_MINUTES,"after":POST_MINUTES},
        "sessions":{k:{"timezone":v[0],"start_hour_local":v[1],"end_hour_local":v[2],
                         "weekdays_only":True} for k,v in SESSIONS.items()},
        "overlap":"Sessions overlap; per-session counts are not additive.",
        "observation":"M1 bid OHLC 60-minute first-passage +1.5/-1 ATR from M5 close; not fill or profit",
        "source_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        "summary":metrics,"events":rows}
    Path("breakout-session-news-report.json").write_text(
        json.dumps(report,default=json_safe,allow_nan=False,indent=2)+"\n")
    for name,item in metrics.items():
        print("SESSION_NEWS_RESULT",name,json.dumps(item),flush=True)
    print("SESSION_NEWS_COMPLETE",len(rows),flush=True)

if __name__=="__main__":
    main()
