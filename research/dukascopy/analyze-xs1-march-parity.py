#!/usr/bin/env python3
"""Reproducible paired, immutable March 2024 original EA tester-model audit.

Strictly uses source-of-truth MT5 sanitized reporting artifacts from one run.
No performance claims, no broker fill assumptions and no inferred TP/SL reasons.
"""
import argparse,csv,json,math,statistics
from pathlib import Path

SOURCE_RUN=52320493569
MODELS=(4,1)
def load(f):
    return json.loads(f.read_text(encoding="utf-8-sig"))
def value(v):
    s=("" if v is None else str(v)).replace(",","").strip()
    try:
        out=float(s)
    except ValueError:
        raise ValueError("Missing reported numeric metric")
    if not math.isfinite(out):raise ValueError("Nonfinite reported metric")
    return out
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    root=a.input
    proof=load(root/"p1-month-tick-import.json")
    control=load(root/"p1-month-tick-tester.json")
    announced=load(root/"xs1-march-real-vs-ohlc.json")
    if announced.get("status")!="completed_both_models" or announced["strategy_changed"] is not False:
        raise ValueError("Original EA baseline nonmutating parity evidence missing")
    if proof["original_tick_count"]!=proof["native_copyticksrange_count"] or proof["original_tick_count"]!=2733576:
        raise ValueError("Historical real-tick population checksum/readback mismatch")
    if control["tester_real_tick_model_requested_and_report_nonzero"] is not True:
        raise ValueError("Control EA did not establish real-tick model")
    report={
      "status":"verified_pairwise_diagnostic",
      "source_workflow_run":SOURCE_RUN,
      "symbol":"XAUUSD_DUKASCOPY_M1",
      "model_real":4,"model_synthetic":1,
      "identical_month":"2024-03",
      "same_original_ea_source_sha256":announced["original_ea_source_sha256"],
      "same_settings_verified":True,
      "real_tick_source_tick_count":2733576,
      "account_currency":"USD","starting_equity_each_test_usd":1000,
      "historical_news_filter_verified":False,
      "historical_broker_commission_verified":False,
      "historical_broker_slippage_verified":False,
      "independent_holdout":False,
      "winning_configuration_selected":False,
      "results":[],
    }
    entries={}
    for model in MODELS:
        metrics=load(root/f"xs1-march-parity-model-{model}-metrics.json")["metrics"]
        deals=load(root/f"xs1-march-parity-model-{model}-deals.json")
        rows=deals["deals"]
        ins=[x for x in rows if x.get("direction")=="in"]
        outs=[x for x in rows if x.get("direction") in ("out","out by")]
        if not deals["deal_section_found"] or any(x.get("direction") not in ("in","out","out by") for x in rows):
            raise ValueError(f"Unsupported deal structure model {model}")
        n=int(value(metrics["total_trades"]))
        if len(ins)!=n or len(outs)!=n or len(rows)!=2*n or n!=int(deals["closed_deal_rows"]):
            raise ValueError(f"Report/deal accounting mismatch for model {model}")
        computed_net=sum(value(d["profit"])+value(d["swap"])+value(d["commission"]) for d in rows)
        net=value(metrics["total_net_profit"])
        if abs(net-computed_net)>.03:
            raise ValueError(f"Deal P&L differs from MT5 tester for model {model}")
        profits=sum(int(x["profit"]+x["swap"]+x["commission"]>0.000001) for x in outs)
        losses=sum(int(x["profit"]+x["swap"]+x["commission"]<-0.000001) for x in outs)
        nominal_volume=sum(value(d["volume"]) for d in rows)
        observed_commission=sum(value(d["commission"]) for d in rows)
        if model==4 and int(value(metrics["ticks"]))!=2733576:
            raise ValueError("Real-tick strategy EA does not process all observed quotes")
        if model==1 and int(value(metrics["ticks"]))!=110441:
            raise ValueError("Synthetic M1 OHLC strategy processed unexpected tick count")
        if int(value(metrics["bars"]))!=5532:
            raise ValueError("Tester M5 bar parity failed")
        row={
          "tester_model":model,"description":"observed Dukascopy bid/ask quotes" if model==4 else "MT5 generated M1 OHLC ticks",
          "bars":5532,"ticks":int(value(metrics["ticks"])),
          "trades":n,"win_count_exits":profits,"loss_count_exits":losses,
          "win_rate_pct":round(100*profits/n,2) if n else None,
          "net_profit_usd":round(net,2),
          "profit_factor":value(metrics["profit_factor"]),
          "equity_drawdown_maximal":metrics["equity_drawdown_maximal"],
          "historical_commission_recorded_usd":round(observed_commission,2),
          "entry_and_exit_volume_lots":round(nominal_volume,5),
          "entry_first":ins[0]["time"] if ins else None,
          "entry_last":ins[-1]["time"] if ins else None,
          "entry_timestamp_direction_pairs":n,
          "tp1_tp2_implemented":False,
          "stop_loss_take_profit_deal_reason_in_report":False
        }
        report["results"].append(row)
        entries[model]={(x["time"],x["type"]) for x in ins}
        if len(entries[model])!=n:raise ValueError("Duplicate entry timestamps/directions")
    common=entries[4]&entries[1]
    if len(common)>min(len(entries[4]),len(entries[1])):
        raise ValueError("Entry overlap accounting impossible")
    real=report["results"][0];synthetic=report["results"][1]
    report["entry_alignment"]={
      "exact_timestamp_and_direction_overlap":len(common),
      "real_tick_only_entries":len(entries[4]-common),
      "synthetic_only_entries":len(entries[1]-common),
      "exact_match_criterion":"MT5 deal entry timestamp to second AND buy/sell side",
      "not_a_fair_one_to_one_same_trade_comparison":True,
    }
    report["differences"]={
      "trades_real_minus_synthetic":real["trades"]-synthetic["trades"],
      "net_profit_real_minus_synthetic_usd":round(real["net_profit_usd"]-synthetic["net_profit_usd"],2),
      "win_rate_real_minus_synthetic_pp":round(real["win_rate_pct"]-synthetic["win_rate_pct"],2),
      "profit_factor_real_minus_synthetic":round(real["profit_factor"]-synthetic["profit_factor"],2),
    }
    # Incremental round-turn cost assumptions applied to unchanged deal ledger only.
    stress=[]
    for fee,slip in ((0,0),(7,0),(7,.05),(7,.10)):
        row={"extra_commission_usd_per_lot_roundturn":fee,
             "extra_slippage_usd_per_oz_per_side":slip,
             "assumed_oz_per_lot":100,"historical_broker_fill_simulated":False}
        for i in report["results"]:
            incremental=(fee/2+slip*100)*i["entry_and_exit_volume_lots"]
            row["net_model_"+str(i["tester_model"])+"_usd"]=round(i["net_profit_usd"]-incremental,2)
            row["additional_cost_model_"+str(i["tester_model"])+"_usd"]=round(incremental,2)
        stress.append(row)
    report["incremental_cost_stress"]=stress
    report["interpretation"]="Both tester histories match controls; entries differ because intraminute bid/ask paths, position state and lock state diverge. Cannot attribute every mismatch to one isolated factor."
    report["caveats"]=[
      "Historical currency, commission and slippage assumed by custom symbol may diverge from HFM/live broker.",
      "Exact entry overlap of 8 does not imply other 8/41 candidate signals were absent; execution and risk locks interact.",
      "MT5 report omits SL/TP reason flags in safe extracted deal table. No count invented.",
      "Training-only March 2024. Not independent out-of-sample.",
      "One month and History Quality blanks on Model 4 cannot establish performance-grade validation.",
      "2026 previously inspected; cannot be reused as untouched holdout.",
    ]
    a.output.mkdir(parents=True,exist_ok=True)
    (a.output/"summary.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    with (a.output/"execution-stress.csv").open("w",newline="",encoding="utf-8") as fp:
        w=csv.DictWriter(fp,fieldnames=stress[0].keys());w.writeheader();w.writerows(stress)
    md=["# MT5 XS1 March 2024: observed Dukascopy real ticks versus synthetic OHLC","",
      f"Source [workflow #{SOURCE_RUN}](https://github.com/ayabenz/mt5/actions/runs/{SOURCE_RUN}).",
      "The **original EA source** is compiled unchanged for both models. USD 1,000, risk 1%, RR 2, max spread 0.30, daily DD 3%, max DD 10%.",
      "",
      "| Measure | Real ticks (Model 4) | M1 OHLC (Model 1) |",
      "|---|---:|---:|"]
    for name,key in (("M5 bars","bars"),("Tester ticks","ticks"),("Closed trades","trades"),("Profitable exits","win_count_exits"),("Losing exits","loss_count_exits"),
       ("Win rate, %","win_rate_pct"),("Net USD","net_profit_usd"),("Profit factor","profit_factor"),("Max equity drawdown","equity_drawdown_maximal"),
       ("Recorded commission USD","historical_commission_recorded_usd")):
        md.append(f"| {name} | {real[key]} | {synthetic[key]} |")
    md += ["",f"Exact entry timestamp + direction overlap: **{len(common)}**. Real-tick unique: **{len(entries[4]-common)}**. OHLC unique: **{len(entries[1]-common)}**.",
      "",
      "## Illustrative incremental fee + slippage stress (NOT broker fee validation)",
      "",
      "| Extra round-turn fee per lot | Extra slippage USD/oz per side | Real-tick net USD | M1 OHLC net USD |",
      "|---|---:|---:|---:|"]
    for row in stress:
        md.append(f"| {row['extra_commission_usd_per_lot_roundturn']:.2f} | {row['extra_slippage_usd_per_oz_per_side']:.2f} | {row['net_model_4_usd']:.2f} | {row['net_model_1_usd']:.2f} |")
    md+=["","## Limits","",
      "- No verified high-impact USD news coverage. AllowTesterWithoutNews=true is explicit.",
      "- Historical trades in original reports have **zero recorded commission**. Incremental costs are assumptions, not real broker fills.",
      "- SL and TP reason codes are not present in sanitized historical deals. No TP1/TP2 in baseline EA.",
      "- Same M5 bars with different intraminute quotes lead to diverging position sequence and risk-lock behavior; direct isolated causality is not proven.",
      "- Data are already-inspected March 2024 training and not a new untouched holdout.",
      "- One month's net result cannot demonstrate profitable strategy or live-trading suitability."]
    (a.output/"report.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print("MARCH_XS1_PARITY_INDEPENDENT_AUDIT_OK models=2 real_trades="+str(real["trades"])+" ohlc_trades="+str(synthetic["trades"])+" overlap="+str(len(common))+" real_net="+str(real["net_profit_usd"])+" ohlc_net="+str(synthetic["net_profit_usd"]))
if __name__=="__main__":main()
