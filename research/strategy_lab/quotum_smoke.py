"""Minimal credential-safe Quotum API probe. No strategy source or market data.

A failed smoke test is classified without logging response body/headers/token.
Not included in automated strategy promotion or backtesting.
"""
import json
import os
import urllib.request
import urllib.error
from ai_provider import settings,NoRedirect

def probe():
    endpoint,model,key=settings()
    opener=urllib.request.build_opener(NoRedirect())
    base=endpoint.rsplit("/chat/completions",1)[0]
    req=urllib.request.Request(base+"/models",headers={
        "Authorization":"Bearer "+key},method="GET")
    try:
        with opener.open(req,timeout=12) as response:
            body=response.read(131073)
        if len(body)>131072:raise ValueError("catalog oversized")
        catalog=json.loads(body)
        listed={x.get("id") for x in catalog.get("data",[]) if isinstance(x,dict)}
        if listed and model not in listed:
            print("QUOTUM_MODEL_NOT_LISTED")
            return 2
        print("QUOTUM_MODEL_CATALOG_REACHABLE")
    except urllib.error.HTTPError as exc:
        print("QUOTUM_CATALOG_HTTP",exc.code)
        return 1
    except (urllib.error.URLError,TimeoutError,OSError) as exc:
        print("QUOTUM_CATALOG_TRANSPORT",type(exc).__name__)
        return 1
    except (ValueError,TypeError,KeyError):
        print("QUOTUM_CATALOG_FORMAT_ERROR")
        return 1
    payload={"model":model,"messages":[{"role":"user",
        "content":"Return exactly this single word: OK"}],"max_tokens":16}
    req=urllib.request.Request(endpoint,data=json.dumps(payload).encode(),headers={
        "Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
    try:
        with opener.open(req,timeout=22) as response:
            body=response.read(16385)
        if len(body)>16384:raise ValueError("probe response oversized")
        result=json.loads(body)
        if not result.get("choices"):
            print("QUOTUM_COMPLETION_EMPTY")
            return 1
        print("QUOTUM_CHAT_COMPLETION_REACHABLE")
        return 0
    except urllib.error.HTTPError as exc:
        print("QUOTUM_CHAT_HTTP",exc.code)
    except (urllib.error.URLError,TimeoutError,OSError) as exc:
        print("QUOTUM_CHAT_TRANSPORT",type(exc).__name__)
    except (ValueError,KeyError,TypeError):
        print("QUOTUM_CHAT_INVALID_RESPONSE")
    return 1

if __name__=="__main__":
    raise SystemExit(probe())
