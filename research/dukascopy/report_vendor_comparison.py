#!/usr/bin/env python3
"""Three-feed one-day paired-UTC spread/price/tick comparison to HFM Demo4.
Eligibility based on minute close only, not EA signals/trade fills.
"""
import argparse,csv,json,math,statistics
from datetime import datetime,timezone,timedelta
from pathlib import Path

DAY="2026-09-15";TOL=0.05;HFM_MEDIAN_REFERENCE=0.34
def q(values):
    a=sorted(float(x) for x in values if math.isfinite(float(x)))
    if not a:return {"n":0,"median":None,"p90":None,"p95":None,"p99":None}
    def p(z):
        i=(len(a)-1)*z;lo=int(i);f=i-lo
        return round(a[lo]*(1-f)+a[min(lo+1,len(a)-1)]*f,5)
    return dict(n=len(a),median=p(.5),p90=p(.9),p95=p(.95),p99=p(.99))
def load(p,key):
    rows={}
    with p.open(encoding="utf-8-sig",newline="") as f:
        for item in csv.DictReader(f):
            t=datetime.strptime(item[key],"%Y.%m.%d %H:%M").replace(tzinfo=timezone.utc)
            k=int(t.timestamp()//60)
            if k in rows:raise ValueError("Duplicate timestamp")
            rows[k]={"ticks":int(item["ticks"])}
            for v in ("bid_open","ask_open","bid_close","ask_close","bid_min","bid_max","ask_min","ask_max"):
                rows[k][v]=float(item[v])
            if rows[k]["ask_close"]<rows[k]["bid_close"] or rows[k]["ticks"]<=0:raise ValueError("Invalid quote")
    return rows
def detect_relative_hour_offset(hfm,vendor):
    # Minimize robust consecutive one-minute Bid price-change disagreement.
    # This detects relative clock alignment but does not prove UTC metadata.
    candidates=[]
    for offset in range(-12,15):
        changes=[abs((hfm[t]["bid_close"]-hfm[t-1]["bid_close"])-
                     (vendor[t-offset*60]["bid_close"]-vendor[t-1-offset*60]["bid_close"]))
                 for t in hfm if t-1 in hfm and t-offset*60 in vendor and t-1-offset*60 in vendor]
        if len(changes)<500:continue
        candidates.append({"hfm_server_minus_vendor_declared_utc_hours":offset,
                           "minute_return_pairs":len(changes),
                           "median_absolute_return_difference":round(statistics.median(changes),6)})
    if len(candidates)<2:raise ValueError("Cannot infer relative source alignment")
    ordered=sorted(candidates,key=lambda v:(v["median_absolute_return_difference"],-v["minute_return_pairs"]))
    best=ordered[0]
    confidence=ordered[1]["median_absolute_return_difference"]/max(best["median_absolute_return_difference"],1e-8)
    return best,round(confidence,3),ordered[:5]

def compare(hfm,vendor,offset):
    # HFM broker-server time UTC+3 estimated from prior independent HFM/Duka study.
    pairs=[(hfm[t],vendor[t-offset*60]) for t in sorted(hfm) if t-offset*60 in vendor]
    if len(pairs)<500:return {"status":"insufficient_pair_coverage","paired_m1":len(pairs)}
    hs=[a["ask_close"]-a["bid_close"] for a,b in pairs]
    vs=[b["ask_close"]-b["bid_close"] for a,b in pairs]
    h=q(hs);v=q(vs)
    diff_bid=q(abs(a["bid_close"]-b["bid_close"]) for a,b in pairs)
    diff_ask=q(abs(a["ask_close"]-b["ask_close"]) for a,b in pairs)
    price_move=sum(int((a["bid_close"]>a["bid_open"])==(b["bid_close"]>b["bid_open"])) for a,b in pairs)
    hcount=sum(a["ticks"] for a,b in pairs);vcount=sum(b["ticks"] for a,b in pairs)
    return {"status":"paired","paired_m1":len(pairs),"hfm_m1_total":len(hfm),
      "vendor_m1_total":len(vendor),"hfm_paired_ticks":hcount,"vendor_paired_ticks":vcount,
      "vendor_tick_count_over_hfm":round(vcount/hcount,5),
      "hfm_spread_usd_per_oz":h,"vendor_spread_usd_per_oz":v,
      "abs_bid_close_diff_usd_per_oz":diff_bid,"abs_ask_close_diff_usd_per_oz":diff_ask,
      "m1_candle_direction_agreement_pct":round(100*price_move/len(pairs),2),
      "hfm_spread_under_0_30":sum(s<=.30+1e-9 for s in hs),
      "vendor_spread_under_0_30":sum(s<=.30+1e-9 for s in vs),
      "median_diff_from_hfm":round(v["median"]-h["median"],5),
      "within_median_target_0_29_to_0_39":.29-1e-9<=v["median"]<=.39+1e-9,
      "day_boundary_loss":True}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    root=a.input
    hfm_csv=root/"hfm-ticks-20260915-minutes.csv"
    hfm_proof=root/"hfm-ticks-20260915-provenance.json"
    if not hfm_csv.exists() or not hfm_proof.exists():raise ValueError("HFM original authenticated source artifact missing")
    proof=json.loads(hfm_proof.read_text(encoding="utf-8-sig"))
    if int(proof["total_observed_ticks"])!=289432 or proof["invalid_bid_ask_quotes"]!=0:
        raise ValueError("Unexpected baseline HFM tick archive/count")
    hfm=load(hfm_csv,"minute_server")
    result={"status":"partial","comparison_date_utc":DAY,"reference_hfm_median":HFM_MEDIAN_REFERENCE,
      "target_range_median":[0.29,0.39],"tolerance_usd_per_oz":TOL,
      "hfm_source_provenance":proof,
      "hfm_timezone_offset_server_minus_utc_assumed_hours":3,
      "hfm_offset_verified_by_broker_metadata":False,
      "sources":{},"recommendation":"no decision until all compared feeds have adequate paired UTC data",
      "limitations":["One already-inspected day only; not a multi-month claim",
                     "Minute-close spread, not spread at EA signal timestamps",
                     "Historical HFM archive may have been supplemented by server",
                     "Exness account variant explicitly recorded",
                     "HistData CSV timestamps initially interpreted as EST fixed UTC-5; observed market-return alignment is additionally tested, and any discrepancy is disclosed",
                     "No commissions, swaps, SL/TP or EA backtests performed"]}
    for name in ("exness","histdata"):
        avail=root/f"{name}-availability.json"
        evidence={"status":"unavailable","reason":"no downloadable validated archive"}
        if avail.exists():
            m=json.loads(avail.read_text(encoding="utf-8-sig"))
            evidence["acquisition"]= {k:v for k,v in m.items() if k not in ("file","url")}
        f=root/f"{name}-minutes.csv";manifest=root/f"{name}-manifest.json"
        if f.exists() and manifest.exists():
            ainfo=json.loads(manifest.read_text(encoding="utf-8-sig"))
            data=load(f,"minute_utc")
            if len(data)!=ainfo["minutes"] or sum(v["ticks"] for v in data.values())!=ainfo["tick_count"]:
                raise ValueError(f"{name} tick provenance mismatch")
            best,margin,candidates=detect_relative_hour_offset(hfm,data)
            offset=best["hfm_server_minus_vendor_declared_utc_hours"]
            evidence={"status":"compared" if ainfo.get("source_data_quality_clean") else "compared_quality_flagged",
                "provenance":ainfo,"relative_time_alignment":{
                    "selected_offset_hours_hfm_server_minus_vendor_declared_utc":offset,
                    "expected_if_vendor_utc_and_hfm_utc_plus_3":3,
                    "offset_matches_declared_timezones":offset==3,
                    "runner_up_fit_ratio":margin,
                    "top_candidates":candidates,
                    "utc_clock_verified_from_provider_metadata":False
                },
                "metrics":compare(hfm,data,offset)}
            if margin<1.5 or evidence["metrics"]["status"]!="paired":evidence["status"]="insufficient_alignment"
        result["sources"][name]=evidence
    if all(x["status"] in ("compared","compared_quality_flagged") for x in result["sources"].values()):
        result["status"]="complete_with_quality_warnings" if any(x["status"]=="compared_quality_flagged" for x in result["sources"].values()) else "complete"
        accepted=[n for n,x in result["sources"].items() if x["metrics"]["within_median_target_0_29_to_0_39"]]
        result["median_matching_sources"]=accepted
        result["median_matching_sources_with_clean_source_data"]=[n for n in accepted if result["sources"][n]["status"]=="compared"]
        result["recommendation"]="needs multi-day confirmation" if accepted else "none of the verified feeds matches median target"
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print("HFM_EXNESS_HISTDATA_PILOT "+json.dumps({"status":result["status"],
        "sources":{k:v["status"] for k,v in result["sources"].items()}}))
if __name__=="__main__":main()
