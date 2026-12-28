#!/usr/bin/env python3
"""Compare two vendor tick feeds without assuming identical server timezone.

Inputs: original Dukascopy tick CSV (UTC) and HFM MT5 native TKC readback
minute summaries. Never claim same-price/order execution based on correlations.
"""
from __future__ import annotations
import argparse,csv,hashlib,json,math,statistics
from collections import Counter,defaultdict
from datetime import datetime,timezone,timedelta
from pathlib import Path

def quant(values):
    s=sorted(v for v in values if math.isfinite(v))
    if not s:return {"n":0,"median":None,"p90":None,"p95":None,"p99":None}
    def q(p):
        a=(len(s)-1)*p;i=int(a);f=a-i
        return round(s[i]*(1-f)+s[min(i+1,len(s)-1)]*f,5)
    return {"n":len(s),"median":q(.5),"p90":q(.9),"p95":q(.95),"p99":q(.99)}
def source_dukascopy(source,output):
    hash=hashlib.sha256()
    grp={}
    count=0;prev=-1;invalid=0
    all_spread=[]
    with source.open("rb") as f:
        line=f.readline();hash.update(line)
        header=next(csv.reader([line.decode("utf-8-sig")]))
        ix={k:header.index(k) for k in ("timestamp","askPrice","bidPrice")}
        for line in f:
            hash.update(line)
            r=next(csv.reader([line.decode("utf-8-sig")]))
            ms=int(r[ix["timestamp"]])
            bid=float(r[ix["bidPrice"]]);ask=float(r[ix["askPrice"]])
            if ms<prev or bid<=0 or ask<bid or not(math.isfinite(bid) and math.isfinite(ask)):
                invalid+=1;continue
            prev=ms
            key=ms//60000
            if key not in grp:
                grp[key]={"time":key,"ticks":0,"bid_open":bid,"ask_open":ask,
                    "bid_close":bid,"ask_close":ask,"bid_min":bid,"bid_max":bid,
                    "ask_min":ask,"ask_max":ask,"samples":[]}
            x=grp[key]
            if x["ticks"]%10==0:x["samples"].append(ask-bid)
            x["ticks"]+=1
            x["bid_close"]=bid;x["ask_close"]=ask
            x["bid_min"]=min(x["bid_min"],bid);x["bid_max"]=max(x["bid_max"],bid)
            x["ask_min"]=min(x["ask_min"],ask);x["ask_max"]=max(x["ask_max"],ask)
            if count%10==0:all_spread.append(ask-bid)
            count+=1
    if count<1000 or invalid>0:raise ValueError("Dukascopy chronology or bid/ask quote invalid")
    for x in grp.values():
        s=sorted(x.pop("samples"))
        x["median_spread_sample"]=s[len(s)//2]
        x["p95_spread_sample"]=s[int((len(s)-1)*.95)]
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(["minute_utc","ticks","bid_open","ask_open","bid_close","ask_close","bid_min","bid_max","ask_min","ask_max","median_spread_sample","p95_spread_sample"])
        for x in sorted(grp.values(),key=lambda z:z["time"]):
            ts=datetime.fromtimestamp(x["time"]*60,tz=timezone.utc).strftime("%Y.%m.%d %H:%M")
            w.writerow([ts,x["ticks"]]+[f"{x[k]:.5f}" for k in ("bid_open","ask_open","bid_close","ask_close","bid_min","bid_max","ask_min","ask_max","median_spread_sample","p95_spread_sample")])
    return {"source":"dukascopy-node@1.52.0 raw tick Bid/Ask UTC",
        "sha256":hash.hexdigest(),"ticks":count,"minutes":len(grp),
        "sampled_intraminute_spread":quant(all_spread)}
def load_minute(path,key):
    data={}
    with path.open(newline="",encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            minute=int(datetime.strptime(r[key],"%Y.%m.%d %H:%M").replace(tzinfo=timezone.utc).timestamp()//60)
            if minute in data:raise ValueError("Duplicate minute in "+path.name)
            data[minute]={k:float(v) for k,v in r.items() if k not in (key,"ticks")}
            data[minute]["ticks"]=int(r["ticks"])
    if len(data)<120:raise ValueError("Insufficient minutes for comparison")
    return data

def align(h,d):
    # HFM tick timestamps are MT5 server timestamps; never infer UTC offset
    # purely from locale. Test whole-hour possibilities and report estimate.
    tests=[]
    for offset in range(-12,15):
        rows=[(h[minute],d[minute-offset*60]) for minute in h if minute-offset*60 in d]
        if len(rows)<90:continue
        abs_delta=[abs(x["bid_close"]-y["bid_close"]) for x,y in rows]
        paired_change=[]
        for m in sorted(h):
            if (m-1) in h and m-offset*60 in d and (m-1)-offset*60 in d:
                paired_change.append(abs((h[m]["bid_close"]-h[m-1]["bid_close"])-
                    (d[m-offset*60]["bid_close"]-d[(m-1)-offset*60]["bid_close"])))
        if not paired_change:continue
        score=statistics.median(paired_change)
        tests.append({"offset_hours_hfm_server_minus_utc":offset,"paired_minutes":len(rows),
                      "median_abs_bid_price_difference":round(statistics.median(abs_delta),5),
                      "median_abs_one_minute_return_difference":round(score,5)})
    if not tests:raise ValueError("No timestamp overlap across tested timezone offsets")
    ordered=sorted(tests,key=lambda x:(x["median_abs_one_minute_return_difference"],-x["paired_minutes"]))
    best=ordered[0]
    # Require clear improvement vs runner-up to call offset strongly suggested.
    confidence=("directional_only" if len(ordered)<2 or
       ordered[1]["median_abs_one_minute_return_difference"] <=
         best["median_abs_one_minute_return_difference"]*1.2 else "clear_relative_minute_return_fit")
    return best,confidence,ordered

def compare(h,d,offset):
    pairs=[(minute,h[minute],d[minute-offset*60]) for minute in sorted(h) if minute-offset*60 in d]
    if len(pairs)<90:raise ValueError("Insufficient aligned market-data minutes")
    diffs={k:[] for k in ("bid_close","ask_close","spread_close","bid_range","ask_range","tick_count_ratio")}
    hs=[];ds=[];candle_agreement=[];tick_h=[];tick_d=[]
    for minute,a,b in pairs:
        diffs["bid_close"].append(a["bid_close"]-b["bid_close"])
        diffs["ask_close"].append(a["ask_close"]-b["ask_close"])
        diff_spread=(a["ask_close"]-a["bid_close"])-(b["ask_close"]-b["bid_close"])
        diffs["spread_close"].append(diff_spread)
        diffs["bid_range"].append((a["bid_max"]-a["bid_min"])-(b["bid_max"]-b["bid_min"]))
        diffs["ask_range"].append((a["ask_max"]-a["ask_min"])-(b["ask_max"]-b["ask_min"]))
        diffs["tick_count_ratio"].append(a["ticks"]/b["ticks"])
        hs.append(a["ask_close"]-a["bid_close"])
        ds.append(b["ask_close"]-b["bid_close"])
        tick_h.append(a["ticks"]);tick_d.append(b["ticks"])
        candle_agreement.append((a["bid_close"]>a["bid_open"])==(b["bid_close"]>b["bid_open"]))
    return {
      "paired_minute_count":len(pairs),
      "hfm_matched_ticks":sum(tick_h),"dukascopy_matched_ticks":sum(tick_d),
      "tick_count_ratio_total_hfm_over_duka":round(sum(tick_h)/sum(tick_d),4),
      "hfm_spread_close":quant(hs),"dukascopy_spread_close":quant(ds),
      "hfm_spread_pass_030":sum(x<=.30 for x in hs),
      "duka_spread_pass_030":sum(x<=.30 for x in ds),
      "abs_bid_close_diff":quant(map(abs,diffs["bid_close"])),
      "abs_ask_close_diff":quant(map(abs,diffs["ask_close"])),
      "abs_spread_diff":quant(map(abs,diffs["spread_close"])),
      "signed_bid_close_difference_median":quant(diffs["bid_close"])["median"],
      "m1_candle_direction_agreement_fraction":round(sum(candle_agreement)/len(candle_agreement),4),
      "source_quote_not_order_fills":True,
      "actual_fees_slippage_or_contract_spec_comparison":False,
      "full_month_coverage_claimed":False
    }

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--duka-raw",type=Path,required=False)
    p.add_argument("--duka-minutes",type=Path,required=True)
    p.add_argument("--hfm-minutes",type=Path,required=True)
    p.add_argument("--hfm-proof",type=Path,required=True)
    p.add_argument("--duka-proof",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    hproof=json.loads(a.hfm_proof.read_text(encoding="utf-8-sig"))
    dproof=json.loads(a.duka_proof.read_text(encoding="utf-8-sig"))
    if not hproof.get("total_observed_ticks",0)>1000 or dproof.get("ticks",0)<=1000:
        raise ValueError("No verified raw vendor tick populations")
    h=load_minute(a.hfm_minutes,"minute_server")
    d=load_minute(a.duka_minutes,"minute_utc")
    if sum(x["ticks"] for x in h.values())!=hproof["total_observed_ticks"]:
        raise ValueError("HFM minute aggregate differs from HFM tick ledger")
    if sum(x["ticks"] for x in d.values())!=dproof["ticks"]:
        raise ValueError("Dukascopy minute aggregate differs from source tick ledger")
    best,conf,offsets=align(h,d)
    comparison=compare(h,d,best["offset_hours_hfm_server_minus_utc"])
    result={
      "status":"observed_tick_feed_comparison" if conf=="clear_relative_minute_return_fit" else "time_alignment_not_independently_confirmed",
      "day_reference":"2026-09-15; HFM uses broker server time, Dukascopy is UTC",
      "hfm":hproof,"dukascopy":dproof,
      "estimated_hfm_server_minus_utc_hours":best["offset_hours_hfm_server_minus_utc"],
      "offset_fit_confidence":conf,
      "offset_fit_candidates":offsets,
      "minute_pair_analysis":comparison,
      "unmatched_hfm_minutes":len(h)-comparison["paired_minute_count"],
      "unmatched_dukascopy_minutes":len(d)-comparison["paired_minute_count"],
      "caveats":["Only one previously inspected date, no claim about June-Nov 2026 distribution",
          "HFM Demo4 quotes vs Dukascopy quotes; not identical market data providers",
          "HFM native archive may have been supplemented by broker network after loading; inspect source_archive_sha256_unchanged_after_mt5",
          "Inferred timezone alignment is based on price return fit, not verified MT5 server UTC offset",
          "Underlying intraminute tick behavior cannot be inferred from per-minute summary alone",
          "Actual execution latency/commission/slippage and TP/SL strategy outcomes are not compared",
          "Not a real-tick EA backtest or untouched out-of-sample study"]}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print("HFM_DUKA_FEED_COMPARE aligned_minutes="+str(comparison["paired_minute_count"])+
        " inferred_offset="+str(result["estimated_hfm_server_minus_utc_hours"])+
        " median_hfm_spread="+str(comparison["hfm_spread_close"]["median"])+
        " median_duka_spread="+str(comparison["dukascopy_spread_close"]["median"])+
        " tick_ratio="+str(comparison["tick_count_ratio_total_hfm_over_duka"]))
if __name__=="__main__":main()
