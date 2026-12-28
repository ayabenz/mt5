#!/usr/bin/env python3
"""Exact cross-year spread distribution + MT5 four-limit sensitivity.

Only additive transaction P/L is summed across independent annual resets.
Percentiles use combined raw spread arrays, never means of yearly percentiles.
"""
from __future__ import annotations
import argparse
import csv
import json
import math
import re
from pathlib import Path
import numpy as np

YEARS=(2023,2024,2025,2026)
LIMITS=(0.30,0.40,0.50,0.70)
SESSIONS=("Asia 00-07 UTC","London 07-13 UTC","New York 13-21 UTC","Other 21-24 UTC")
def numeric(value):
    s=str(value or "").strip().replace(" ","")
    if not s or s.lower() in ("none","nan","inf"):
        return None
    if "," in s and "." in s:s=s.replace(",","")
    elif "," in s:
        x=s.rsplit(",",1)[-1]
        s=s.replace(",","" if len(x)==3 else ".")
    try:
        n=float(s)
        return n if math.isfinite(n) else None
    except ValueError:return None
def stat(arr):
    a=np.asarray(arr,dtype=np.float64)
    a=a[np.isfinite(a)&(a>=0)]
    if not len(a):return {"n":0,"median":None,"p90":None,"p95":None,"p99":None,"mean":None,
                           "pass_counts":{f"{t:.2f}":0 for t in LIMITS}}
    p=np.quantile(a,[.5,.9,.95,.99],method="linear")
    return {"n":int(len(a)),"median":round(float(p[0]),5),
            "p90":round(float(p[1]),5),"p95":round(float(p[2]),5),
            "p99":round(float(p[3]),5),"mean":round(float(a.mean()),5),
            "pass_counts":{f"{t:.2f}":int(np.count_nonzero(a<=t+1e-9)) for t in LIMITS}}
def load_json(p):
    if not p.exists():raise FileNotFoundError(str(p))
    return json.loads(p.read_text(encoding="utf-8-sig"))
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    opts=ap.parse_args()
    opts.output.mkdir(parents=True,exist_ok=True)
    sources=[]
    scenario_list=[]
    for year in YEARS:
        info=load_json(opts.input/f"spread-{year}.json")
        scenario=load_json(opts.input/f"spread-scenarios-{year}.json")
        if info.get("year")!=year or len(scenario)!=4:
            raise ValueError(f"Year or scenario mismatch: {year}")
        if [round(float(s["max_spread_usd"]),2) for s in scenario]!=list(LIMITS):
            raise ValueError(f"Not the four fixed threshold scenarios in {year}")
        if not all(s.get("tester_parameter_marker_verified") is True for s in scenario):
            raise ValueError(f"MT5 parameter provenance unverified {year}")
        if info.get("matched_to_exact_m1_start",0)<.998*info.get("mt5_signal_events",1):
            raise ValueError(f"Unmatched MT5 M5 candidate times: {year}")
        f=opts.input/f"spread-{year}.npz"
        with np.load(f,allow_pickle=False) as data:
            arrays={key:data[key].copy() for key in (
                 "historical_open","historical_close","historical_session",
                 "signal_hist_open","signal_hist_close","signal_mt5_quote","signal_session",
                 "signal_pass_030","signal_pass_040","signal_pass_050","signal_pass_070")}
        if len(arrays["historical_close"])!=info["m1_observations"] or len(arrays["signal_mt5_quote"])!=info["mt5_signal_events"]:
            raise ValueError(f"Corrupted per-year spread-only observations: {year}")
        sources.append((year,info,arrays))
        scenario_list.extend(scenario)
    combined={}
    session_ids=[(name, i) for i,name in enumerate(SESSIONS)]+[("All sessions",None)]
    for name,which in session_ids:
        def join(key,category):
            return np.concatenate([
                ar[key] if which is None else ar[key][ar[category]==which]
                for _,_,ar in sources])
        native_pass={f"{t:.2f}":int(join(key,"signal_session").sum())
                     for t,key in zip(LIMITS,("signal_pass_030","signal_pass_040","signal_pass_050","signal_pass_070"))}
        if any(native_pass[f"{a:.2f}"]>native_pass[f"{b:.2f}"] for a,b in zip(LIMITS,LIMITS[1:])):
            raise ValueError("MT5 native spread pass rates cannot decrease for larger thresholds")
        combined[name]={
          "observed_duka_all_m1":{
             "ask_minus_bid_open":stat(join("historical_open","historical_session")),
             "ask_minus_bid_close":stat(join("historical_close","historical_session"))},
          "raw_ea_signals":{
             "simulated_mt5_quote":stat(join("signal_mt5_quote","signal_session")),
             "mt5_native_strict_pass_counts":native_pass,
             "matched_dukascopy_open":stat(join("signal_hist_open","signal_session")),
             "matched_dukascopy_close":stat(join("signal_hist_close","signal_session"))}}
    allSim=combined["All sessions"]["raw_ea_signals"]["simulated_mt5_quote"]
    if allSim["n"]!=sum(v["mt5_signal_events"] for _,v,_ in sources):
        raise ValueError("Signal aggregation row count mismatch")
    if allSim["n"]!=8010:
        raise ValueError(f"Candidate signal count differs from audited 8010: {allSim['n']}")
    scenario_summary=[]
    for limit in LIMITS:
        rows=[x for x in scenario_list if round(float(x["max_spread_usd"]),2)==limit]
        count=sum(int(r["total_trades"]) for r in rows)
        net=sum(numeric(r["net_profit_usd"]) for r in rows if numeric(r["net_profit_usd"]) is not None)
        grossProfit=[numeric(r.get("gross_profit_usd")) for r in rows]
        grossLoss=[numeric(r.get("gross_loss_usd")) for r in rows]
        pf=(sum(grossProfit)/abs(sum(grossLoss))) if all(x is not None for x in grossProfit+grossLoss) and sum(grossLoss)<0 else None
        if len(rows)!=4:raise ValueError("Missing scenario year")
        years=[]
        for r in rows:
            raw_dd=str(r.get("equity_drawdown_maximal",""))
            match=re.search(r"\(([\d.,]+)\s*%\)",raw_dd)
            years.append({
                "year":int(r["year"]),"trades":int(r["total_trades"]),
                "net_profit_usd":numeric(r["net_profit_usd"]),
                "pf_reported":numeric(r["profit_factor"]),
                "max_equity_dd_pct":numeric(match.group(1)) if match else None,
                "history_quality":r.get("history_quality"),
                "tester_bars":int(r["processed_bars"])})
        scenario_summary.append({
            "max_spread_usd":limit,
            "raw_candidate_pass_at_mt5_quote":combined["All sessions"]["raw_ea_signals"]["mt5_native_strict_pass_counts"][f"{limit:.2f}"],
            "raw_candidate_pass_pct":round(100*combined["All sessions"]["raw_ea_signals"]["mt5_native_strict_pass_counts"][f"{limit:.2f}"]/allSim["n"],2),
            "executed_trades_four_independent_years":count,
            "sum_independent_year_net_profit_usd":round(net,2),
            "gross_aggregation_pf":round(pf,4) if pf is not None else None,
            "annual_runs":years,
            "not_forward_test_or_optimized_pnl":True})
    if scenario_summary[0]["executed_trades_four_independent_years"]!=67:
        raise ValueError("0.30 baseline trade count differs from verified 67")
    output={
       "status":"complete","years":list(YEARS),"instrument":"XAUUSD",
       "source":"Dukascopy native M1 bid/ask OHLC, source SHA256 per year verified",
       "quantity_unit":"USD per troy ounce","thresholds":list(LIMITS),
       "session_definitions":"UTC non-overlapping fixed; Asia [00,07), London [07,13), NY [13,21), Other [21,24). Not DST-adjusted.",
       "source_observed_tick_spread":False,"mt5_true_tick_history":False,
       "matched_mt5_raw_signals":allSim["n"],
       "source_m1_exact_matching":sum(v["matched_to_exact_m1_start"] for _,v,_ in sources),
       "source_m1_unmatched_signals":sum(v["unmatched_m1_signal_events"] for _,v,_ in sources),"per_year_rows":[{
          "year":year,"observed_m1":info["m1_observations"],"signals":info["mt5_signal_events"],
          "unmatched_dukascopy_m1_timestamps":info["unmatched_m1_signal_events"],
          "raw_signal_median_sim":info["raw_candidate_spread"]["All sessions"]["mt5_simulated_quote"]["median"],
          "raw_signal_median_source_close":info["raw_candidate_spread"]["All sessions"]["dukascopy_same_m1_close"]["median"],
          "sim_vs_source_close":info["mt5_simulated_vs_source_m1_close"]} for year,info,_ in sources],
       "by_session":combined,
       "scenario_results":scenario_summary,
       "limitations":[
        "M1 historical bid/ask endpoints are not tick-by-tick observed spread.",
        "MT5 quotes sampled at first simulated tick of new M5 bar for raw candidate signals.",
        "Session UTC buckets approximate sessions, daylight-saving schedules not applied.",
        "A change of MaxSpreadPrice changes order eligibility, NOT actual historical bid/ask quotes.",
        "Scenario results are independent annual USD 1000 resets, not compounding or a continuous equity curve.",
        "Backtest History Quality 0% and historical USD news filter unavailable; scenarios are diagnostic, NOT performance-grade.",
        "All 2023–2026 data already inspected; there is no untouched holdout in this comparison."]}
    (opts.output/"summary.json").write_text(json.dumps(output,indent=2),encoding="utf-8")
    with (opts.output/"session-spreads.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(["session","population","spread_type","n","median","p90","p95","p99","pass_basis","pass_0.30","pass_0.40","pass_0.50","pass_0.70"])
        for name,row in combined.items():
            for population in ("observed_duka_all_m1","raw_ea_signals"):
                for typ,s in row[population].items():
                    if not isinstance(s,dict) or "n" not in s:
                        continue  # Independent MQL5 native threshold count mapping, not a distribution row.
                    is_native=(population=="raw_ea_signals" and typ=="simulated_mt5_quote")
                    counts=row[population]["mt5_native_strict_pass_counts"] if is_native else s["pass_counts"]
                    basis="native_mql5_strict" if is_native else "observed_float_1e-9"
                    w.writerow([name,population,typ,s["n"],s["median"],s["p90"],s["p95"],s["p99"],basis]+[counts[f"{t:.2f}"] for t in LIMITS])
    with (opts.output/"scenario-results.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(["threshold","raw_signal_pass","raw_signal_pass_pct","trades","sum_independent_year_net_usd","pooled_profit_factor"])
        for s in scenario_summary:w.writerow([s["max_spread_usd"],s["raw_candidate_pass_at_mt5_quote"],s["raw_candidate_pass_pct"],s["executed_trades_four_independent_years"],s["sum_independent_year_net_profit_usd"],s["gross_aggregation_pf"]])
    lines=["# Dukascopy XAUUSD Spread Audit, 2023–2026","",
           "Source Dukascopy Bid/Ask M1 OHLC; tester simulated quotes are not real ticks.",
           "Non-overlapping fixed UTC sessions: Asia 00–07, London 07–13, New York 13–21; 21–24 Other.",
           "All values are USD per troy ounce (not pips or percentages).",
           "",
           "## Spread of all observed M1 candles (Bid/Ask close)","",
           "| Session | M1 candles | Median | P90 | P95 | P99 |","|---|---:|---:|---:|---:|---:|"]
    for name,row in combined.items():
        s=row["observed_duka_all_m1"]["ask_minus_bid_close"]
        lines.append(f"| {name} | {s['n']:,} | {s['median']:.3f} | {s['p90']:.3f} | {s['p95']:.3f} | {s['p99']:.3f} |")
    lines+=["","## Spread at 8,010 raw EA candidate signals","",
            "| Session | Signals | MT5 median | MT5 P90 | MT5 P95 | MT5 P99 | Dukascopy M1 close median |",
            "|---|---:|---:|---:|---:|---:|---:|"]
    for name,row in combined.items():
        s=row["raw_ea_signals"]["simulated_mt5_quote"];h=row["raw_ea_signals"]["matched_dukascopy_close"]
        if not s["n"]:continue
        lines.append(f"| {name} | {s['n']:,} | {s['median']:.3f} | {s['p90']:.3f} | {s['p95']:.3f} | {s['p99']:.3f} | {h['median']:.3f} |")
    lines+=["",f"Exact Dukascopy M1 matching: {output['source_m1_exact_matching']:,}/{allSim['n']:,}; unmatched={output['source_m1_unmatched_signals']} (source data not filled).",
            "","## Max-spread sensitivity (one change only; original EA untouched)","",
            "| Max spread | Raw candidate pass | % of raw | Executed trades | Sum annual net USD* | Pooled PF* |",
            "|---|---:|---:|---:|---:|---:|"]
    for s in scenario_summary:
        lines.append(f"| {s['max_spread_usd']:.2f} | {s['raw_candidate_pass_at_mt5_quote']:,} | {s['raw_candidate_pass_pct']:.2f}% | {s['executed_trades_four_independent_years']} | {s['sum_independent_year_net_profit_usd']:,.2f} | {s['gross_aggregation_pf'] if s['gross_aggregation_pf'] is not None else 'N/A'} |")
    lines+=["","*The four annual tests use separate USD 1,000 accounts and reset risk each year; not a continuous equity curve.",
            "Widening a spread filter changes allowed orders, not the observed source spread or simulated tick prices.",
            "History Quality=0% in previous tests, high-impact USD news unavailable, bid/ask M1 not raw real ticks.",
            "This is a diagnostic sensitivity experiment, not a recommended profitable configuration."]
    (opts.output/"report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print("DUKA_SPREAD_AUDIT_COMPLETE years=4 raw_candidates=8010 four_scenarios=4",flush=True)
    for s in scenario_summary:print(f"DUKA_SPREAD_VARIANT limit={s['max_spread_usd']:.2f} candidates={s['raw_candidate_pass_at_mt5_quote']} trades={s['executed_trades_four_independent_years']} net_usd={s['sum_independent_year_net_profit_usd']:.2f}",flush=True)

if __name__=="__main__":
    main()
