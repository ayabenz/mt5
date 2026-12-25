"""Bounded rate-limit and circuit-breaker policy; no tokens, headers or bodies in journals."""
import datetime as dt
import email.utils
import math

UTC=dt.timezone.utc
MAX_ATTEMPTS=3
BACKOFF=(30,60)
IN_RUN_WAIT_LIMIT=60
COOLDOWN_SECONDS={"rate_limit":900,"quota":86400,"auth":21600,
                  "server":900,"network":900,"invalid_response":900,"other":3600}
MAX_COOLDOWN=86400

def now_utc():
    return dt.datetime.now(UTC)

def iso(value):
    return value.astimezone(UTC).isoformat(timespec="seconds")

def safe_retry_after(value,now=None):
    """Number of seconds until retry; supports RFC 7231 date and seconds."""
    if not value: return None
    now=now or now_utc()
    try:
        if len(str(value))<12:
            seconds=float(str(value).strip())
            return min(MAX_COOLDOWN,max(0,int(math.ceil(seconds)))) if math.isfinite(seconds) else None
        future=email.utils.parsedate_to_datetime(value)
        if future.tzinfo is None: return None
        return min(MAX_COOLDOWN,max(0,int(math.ceil((future-now).total_seconds()))))
    except (ValueError,TypeError,OverflowError,IndexError):
        return None

def classify_http(code):
    if code==429: return "rate_limit"
    if code in (401,403): return "auth"
    if code in (402,):
        return "quota"
    if code in (408,425,500,502,503,504): return "server"
    if 500<=code<=599: return "server"
    return "other"

def retry_wait(category,attempt,retry_after=None):
    """Return seconds to wait for a local retry or None for a persistent cooldown."""
    if category not in ("rate_limit","server","network") or attempt>=MAX_ATTEMPTS:
        return None
    wait=BACKOFF[attempt-1]
    if retry_after is not None: wait=max(wait,retry_after)
    return wait if wait<=IN_RUN_WAIT_LIMIT else None

def cooldown_until(category,now=None,retry_after=None):
    now=now or now_utc()
    seconds=COOLDOWN_SECONDS.get(category,COOLDOWN_SECONDS["other"])
    if retry_after is not None: seconds=max(seconds,retry_after)
    return iso(now+dt.timedelta(seconds=min(MAX_COOLDOWN,seconds)))

def active_cooldown(records,now=None):
    now=now or now_utc()
    # Latest recorded outcome controls recovery; a later success clears stale cooldowns.
    for record in reversed(records):
        state=record.get("api_health") or {}
        if not state: continue
        if state.get("status")=="success": return None
        until=state.get("cooldown_until")
        if not isinstance(until,str): continue
        try:
            expiry=dt.datetime.fromisoformat(until.replace("Z","+00:00"))
            if expiry.tzinfo is None: continue
            return {"category":str(state.get("category","other"))[:32],
                    "cooldown_until":iso(expiry)} if expiry>now else None
        except ValueError:
            continue
    return None

def audit(status,category="none",attempts=0,now=None,retry_after=None):
    result={"status":status,"category":category,"attempts":attempts,
            "secret_exposed":False}
    if status=="unavailable":
        result["cooldown_until"]=cooldown_until(category,now,retry_after)
    return result
