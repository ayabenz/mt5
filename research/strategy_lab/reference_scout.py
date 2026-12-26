"""Read-only public research reference inventory for the NVIDIA strategy architect.

Public descriptions are untrusted and never imported or executed. Stars and
descriptions are discovery hints, NOT backtest evidence or profitability proof.
"""
import json
import base64
import re
import subprocess

REFERENCES=(
 {"title":"MQL5 technical indicators","url":"https://www.mql5.com/en/docs/indicators","type":"official_docs"},
 {"title":"MQL5 iCustom indicator integration","url":"https://www.mql5.com/en/docs/indicators/icustom","type":"official_docs"},
 {"title":"MQL5 CopyBuffer indexing","url":"https://www.mql5.com/en/docs/series/copybuffer","type":"official_docs"},
 {"title":"TA-Lib library","url":"https://github.com/TA-Lib/ta-lib","type":"source_reference"},
 {"title":"pandas-ta indicator examples","url":"https://github.com/twopirllc/pandas-ta","type":"source_reference"},
 {"title":"SMC FVG, liquidity and structure examples","url":"https://github.com/joshyattridge/smart-money-concepts","type":"unreviewed_idea_reference"},
 {"title":"Alternative SMC vectorized examples","url":"https://github.com/Khaymat/pyvsmc","type":"unreviewed_idea_reference"},
 {"title":"TA-Lib Python indicator definitions","url":"https://github.com/TA-Lib/ta-lib-python","type":"source_reference"},

)
# Fixed, reviewed discovery targets; external text is untrusted data, not code to run.
SOURCE_TARGETS=(
 ("TA-Lib/ta-lib","main","src/ta_func/ta_MACD.c","MACD EMA differential and smoothing"),
 ("TA-Lib/ta-lib","main","src/ta_func/ta_ADX.c","Wilder directional movement and ADX"),
 ("TA-Lib/ta-lib","main","src/ta_func/ta_KAMA.c","Adaptive moving average"),
 ("freqtrade/freqtrade","develop","docs/strategy-101.md","Entry/exit and lookahead checks"),
 ("joshyattridge/smart-money-concepts","master","smartmoneyconcepts/smc.py","FVG and market structure; check future confirmation"),
)
def read_source_references(fetch=None):
    """Read bounded text evidence from allowlisted public paths; never import it."""
    if fetch is None:
        def fetch(path):
            return json.loads(subprocess.check_output(["gh","api",path],
                timeout=8,stderr=subprocess.DEVNULL))
    result=[]
    for repo,ref,path,topic in SOURCE_TARGETS:
        try:
            obj=fetch("repos/"+repo+"/contents/"+path+"?ref="+ref)
            sha=obj.get("sha","")
            if obj.get("encoding")!="base64" or not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}",sha):
                continue
            if obj.get("size",0)>250000:
                continue
            raw=base64.b64decode(obj["content"])
            if len(raw)>250000:continue
            lines=raw.decode("utf-8").splitlines()
            # Select small relevant lines for analysis, not a whole source dump.
            terms=("ema","adx","directional","lookahead","fvg","swing","kama","signal","entry","exit")
            selected=[{"line":i+1,"text":line.strip()[:220]}
                for i,line in enumerate(lines)
                if line.strip() and any(t in line.lower() for t in terms)][:24]
            result.append({"title":repo+" / "+path,"url":"https://github.com/"+repo+"/blob/"+ref+"/"+path,
                "type":"untrusted_source_evidence","blob_sha":sha,"topic":topic,
                "source_excerpt":selected,"not_for_execution":True,
                "profitability_unverified":True})
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired,
                ValueError,KeyError,TypeError,AttributeError):
            continue
    return result

def find_references():
    result=list(REFERENCES)
    result.extend(read_source_references())
    try:
        raw=subprocess.check_output(["gh","api",
            "search/repositories?q=technical+analysis+indicator+language%3APython&sort=stars&order=desc&per_page=5"],
            timeout=12,stderr=subprocess.DEVNULL)
        response=json.loads(raw)
        for r in response.get("items",[])[:5]:
            url=r.get("html_url","")
            if not url.startswith("https://github.com/"):continue
            result.append({"title":str(r.get("full_name",""))[:100],
                "url":url[:300],"type":"unreviewed_code_reference",
                "description":str(r.get("description") or "")[:200],
                "stars":int(r.get("stargazers_count") or 0),
                "license":(r.get("license") or {}).get("spdx_id")})
    except (subprocess.CalledProcessError,subprocess.TimeoutExpired,
            ValueError,KeyError,TypeError):
        pass
    return result
