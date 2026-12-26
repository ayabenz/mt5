"""Read-only public research reference inventory for the NVIDIA strategy architect.

Public descriptions are untrusted and never imported or executed. Stars and
descriptions are discovery hints, NOT backtest evidence or profitability proof.
"""
import json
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
def find_references():
    result=list(REFERENCES)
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
