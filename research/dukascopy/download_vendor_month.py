#!/usr/bin/env python3
"""Small auditable public archive fetch: one requested month, no scraping loops.
Missing sources are recorded in JSON; no alternate feed silently substituted.
"""
import argparse,hashlib,json,os,re,time,zipfile
from pathlib import Path
import requests
from bs4 import BeautifulSoup

MAX_BYTES=550_000_000
def get_to_file(session,url,out,method="GET",data=None,headers=None):
    with session.request(method,url,data=data,headers=headers,stream=True,timeout=(20,160),allow_redirects=True) as r:
        r.raise_for_status()
        content_type=r.headers.get("Content-Type","").lower()
        clen=int(r.headers.get("Content-Length","0") or 0)
        if clen>MAX_BYTES:raise ValueError("Archive exceeds size safety cap")
        if "text/html" in content_type:raise ValueError("Server returned HTML, not a tick archive")
        out.parent.mkdir(parents=True,exist_ok=True)
        total=0;h=hashlib.sha256()
        with out.open("wb") as f:
            for b in r.iter_content(1<<20):
                if not b:continue
                total+=len(b)
                if total>MAX_BYTES:raise ValueError("Download exceeded size cap")
                f.write(b);h.update(b)
    if total<1000 or not zipfile.is_zipfile(out):raise ValueError("Unavailable/invalid ZIP response")
    return {"bytes":total,"sha256":h.hexdigest()}
def fetch_exness(session,directory):
    # Exness variants are NOT equivalent to one another or HFM account type.
    symbols=("XAUUSD","XAUUSD_Raw_Spread","XAUUSD_Standart_Plus","XAUUSDm")
    trials=[]
    for sym in symbols:
        url=f"https://ticks.ex2archive.com/ticks/{sym}/2026/09/Exness_{sym}_2026_09.zip"
        path=directory/f"exness-{sym}.zip"
        try:
            meta=get_to_file(session,url,path)
            return {"status":"downloaded","provider":"exness","variant":sym,"url":url,"file":str(path),**meta,"attempts":trials}
        except (requests.RequestException,ValueError,OSError) as e:
            path.unlink(missing_ok=True)
            trials.append({"variant":sym,"error_type":type(e).__name__})
    return {"status":"unavailable","provider":"exness","attempts":trials}
def fetch_histdata(session,directory):
    url="https://www.histdata.com/download-free-forex-historical-data/?/ascii/tick-data-quotes/xauusd/2026/9"
    path=directory/"histdata-202609.zip"
    try:
        page=session.get(url,timeout=40)
        page.raise_for_status()
        soup=BeautifulSoup(page.content,"html.parser")
        tag=soup.find("input",{"id":"tk"})
        if tag is None or not tag.get("value"):raise ValueError("HistData download token missing")
        body={"tk":tag["value"],"date":"2026","datemonth":"202609","platform":"ASCII","timeframe":"T","fxpair":"XAUUSD"}
        result=get_to_file(session,"https://www.histdata.com/get.php",path,"POST",data=body,
            headers={"Referer":url,"Origin":"https://www.histdata.com","Content-Type":"application/x-www-form-urlencoded"})
        return {"status":"downloaded","provider":"histdata","source_page":url,"file":str(path),**result}
    except (requests.RequestException,ValueError,OSError) as e:
        path.unlink(missing_ok=True)
        return {"status":"unavailable","provider":"histdata","reason_type":type(e).__name__}
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--source",choices=("histdata","exness"),required=True)
    ap.add_argument("--dir",type=Path,required=True)
    args=ap.parse_args()
    args.dir.mkdir(parents=True,exist_ok=True)
    with requests.Session() as s:
        s.headers["User-Agent"]="Mozilla/5.0 (compatible; MT5 comparative research; one month)"
        result=fetch_exness(s,args.dir) if args.source=="exness" else fetch_histdata(s,args.dir)
    (args.dir/f"{args.source}-availability.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print("VENDOR_ARCHIVE "+json.dumps({k:v for k,v in result.items() if k not in ("file","url")}))
    if result["status"]!="downloaded":raise SystemExit("Archive not retrieved: metrics intentionally unavailable")
if __name__=="__main__":main()
