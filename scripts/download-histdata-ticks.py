#!/usr/bin/env python3
"""Download one original HistData XAUUSD ASCII tick ZIP; never repackage tick data.
This is a single-month, rate-limited smoke test of the public free download.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import zipfile
from pathlib import Path

import requests
from bs4 import BeautifulSoup

URLS = (
    "https://www.histdata.com/download-free-forex-historical-data/?/ascii/tick-data-quotes/xauusd/{year}/{month}",
    "https://www.histdata.com/download-free-forex-data/?/ascii/tick-data-quotes/xauusd/{year}/{month}",
)
POST_URL = "https://www.histdata.com/get.php"
MAX_BYTES = 800 * 1024 * 1024

def download(month, out):
    year, mon = month[:4], str(int(month[4:]))
    sess = requests.Session()
    sess.headers.update({"User-Agent": "Mozilla/5.0 (compatible; MT5-HistData-monthly-archive/1.0)"})
    token, referer = None, None
    for template in URLS:
        url = template.format(year=year,month=mon)
        try:
            response = sess.get(url, timeout=60)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, "html.parser")
            input_tag = soup.find("input", {"id":"tk"}) or soup.find("input", {"name":"tk"})
            if input_tag and input_tag.get("value"):
                token, referer = input_tag["value"], url
                break
        except requests.RequestException as e:
            print(f"Download page unavailable for candidate: {type(e).__name__}", file=sys.stderr)
    if not token:
        raise RuntimeError("HistData month download token unavailable; website may require interactive download or changed its format")
    data = {"tk": token, "date": year, "datemonth": month, "platform": "ASCII", "timeframe": "T", "fxpair": "XAUUSD"}
    path = out / f"HISTDATA_COM_ASCII_XAUUSD_T{month}.zip"
    tmp = path.with_suffix(".zip.partial")
    headers = {"Referer":referer,"Origin":"https://www.histdata.com"}
    downloaded = 0
    try:
        with sess.post(POST_URL,data=data,headers=headers,timeout=(30,180),stream=True) as response:
            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "")
            print(f"HistData response content-type={content_type}")
            with tmp.open("wb") as fp:
                for chunk in response.iter_content(chunk_size=1024*1024):
                    if chunk:
                        downloaded += len(chunk)
                        if downloaded > MAX_BYTES:
                            raise RuntimeError("HistData monthly ZIP exceeds 800 MiB safety limit")
                        fp.write(chunk)
        if not zipfile.is_zipfile(tmp):
            raise RuntimeError("HistData returned a non-ZIP response (possibly an error or access restriction)")
        first = None
        count_sample = 0
        with zipfile.ZipFile(tmp) as archive:
            members = [i for i in archive.infolist() if i.filename.lower().endswith(".csv")]
            if len(members)!=1 or any(i.file_size > 3_000_000_000 for i in members):
                raise RuntimeError("Unexpected ZIP contents or expanded size")
            member=members[0]
            if ".." in Path(member.filename).parts:
                raise RuntimeError("Unsafe ZIP entry name")
            with archive.open(member) as fp:
                for line in fp:
                    if not line.strip():
                        continue
                    if len(line)>256:
                        raise RuntimeError("Unexpected tick record length")
                    decoded=line.decode("ascii",errors="strict").strip()
                    cols=decoded.split(",")
                    if len(cols)!=4 or not re.fullmatch(r"\\d{8} \\d{9}",cols[0]):
                        raise RuntimeError(f"HistData ASCII tick schema mismatch: member={member.filename!r}, first_line={decoded[:120]!r}")
                    if not cols[0].startswith(month):
                        raise RuntimeError("Tick timestamp does not match requested month")
                    bid,ask=float(cols[1]),float(cols[2])
                    if bid<=0 or ask<bid: raise RuntimeError("Invalid Bid/Ask")
                    first=first or cols[0]
                    count_sample+=1
                    if count_sample>=1000: break
        if count_sample==0:
            raise RuntimeError("ZIP CSV has no valid tick samples")
        h=hashlib.sha256()
        with tmp.open("rb") as fp:
            for block in iter(lambda:fp.read(1024*1024),b""):
                h.update(block)
        os.replace(tmp,path)
        out.joinpath("download-result.json").write_text(json.dumps({
            "status":"download_verified_sample",
            "source":"HistData.com",
            "symbol":"XAUUSD",
            "month":month,
            "format":"Generic ASCII tick",
            "timezone":"EST fixed UTC-05 no DST (per HistData docs)",
            "zip_filename":path.name,
            "zip_bytes":path.stat().st_size,
            "sha256":h.hexdigest(),
            "csv_member":member.filename,
            "csv_uncompressed_bytes":member.file_size,
            "first_sample_timestamp":first,
            "sample_rows_checked":count_sample,
            "all_rows_validated":False,
            "coverage_complete":False,
            "hfm_equivalent":False,
        },indent=2),encoding="utf-8")
        print(f"Verified ZIP: month={month} bytes={path.stat().st_size} tick_samples={count_sample}; coverage unverified")
    finally:
        tmp.unlink(missing_ok=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--month",default="202301")
    p.add_argument("--output",default="histdata-download")
    args=p.parse_args()
    if not re.fullmatch(r"202[3-6](0[1-9]|1[0-2])",args.month): raise SystemExit("Month must be in 202301..202612")
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    download(args.month,out)
