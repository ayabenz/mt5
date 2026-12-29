#!/usr/bin/env python3
"""Aggregate pinned, successful per-month Exness V5.7 research outcomes without holdout leakage."""
import argparse,json,calendar
from pathlib import Path

EXPECTED=[f"{year:04d}{month:02d}" for year,months in [(2025,range(1,13)),(2026,range(1,2))] for month in months]
MISSING=[f"{year:04d}{month:02d}" for year in (2023,2024) for month in range(1,13)]
def aggregate(root,months):
    if not months:raise ValueError("No requested months")
    if len(set(months))!=len(months) or any(m not in EXPECTED for m in months):
        raise ValueError("Requested months must be unique inside allowed 202501-202601 training/validation")
    items=[];sum_market_r=0.;sum_zone_r=0.;counts={}
    for month in months:
        folder=Path(root)/month
        status=json.loads((folder/"smoke-status.json").read_text(encoding="utf-8-sig"))
        signal=json.loads((folder/"signal-outcomes.json").read_text(encoding="utf-8-sig"))
        compare=json.loads((folder/"entry-comparison.json").read_text(encoding="utf-8-sig"))
        parity=json.loads((folder/"parity.json").read_text(encoding="utf-8-sig"))
        price=json.loads((folder/"level-parity.json").read_text(encoding="utf-8-sig"))
        if status["window"]!=month or compare["signals"]!=signal["setups"] or not (0<compare["signals"]<50000):
            raise ValueError("Month-count consistency failed "+month)
        if compare["status"]!="OFFLINE_PAIRED_ENTRY_COMPARISON_NOT_BROKER_EXECUTION":
            raise ValueError("Unexpected comparator status "+month)
        precise=(signal["level_source"]=="P2_ASOF_EIGHT_DECIMAL_PARITY_VERIFIED")
        if not precise:
            if month not in ("202501","202502") or signal["level_source"]!="P0_TWO_DECIMAL_LEVELS_ONLY" or price["status"]!="WARMUP_ASOF_NOT_AVAILABLE":
                raise ValueError("Unapproved missing native MTF as-of provenance "+month)
            if compare["source_levels"]!="P0_ROUNDED_LEVELS":
                raise ValueError("Level mode mismatch "+month)
        elif parity["parity"]["missing"] or parity["parity"]["extra"] or price["status"]!="PASS":
            raise ValueError("Native-vs-asof parity failure "+month)
        group="TRAINING" if month<="202504" else "VALIDATION"
        summary=dict(month=month,group=group,precise_asof_verified=precise,signals=signal["setups"],ticks=compare["quotes"],
           signal_tp1=signal["tp1_touched"],signal_tp2=signal["tp2_touched"],
           signal_sl_first=signal["outcomes"].get("SL_BEFORE_TP1",0),
           signal_tp1_then_sl=signal["outcomes"].get("TP1_THEN_SL",0),
           signal_censored=signal["outcomes"].get("CENSORED_END_OF_DATA",0))
        for mode in ("market","zone"):
            c=compare[mode]
            summary[mode]=dict(entered=c["entered"],closed=c["closed"],tp1=c["tp1_of_entered"],
              tp2=c["tp2_of_entered"],sum_r_closed=c["sum_r_closed"],
              mean_r_closed=c["mean_r_closed"],positive_r_closed=c["positive_r_closed"],
              modeled_pf=c["profit_factor_net_r"],events=c["events"])
        items.append(summary)
    groups={}
    for group in ("TRAINING","VALIDATION"):
        relevant=[r for r in items if r["group"]==group]
        if not relevant:continue
        v={}
        for key in ("signals","ticks","signal_tp1","signal_tp2","signal_sl_first","signal_tp1_then_sl","signal_censored"):
            v[key]=sum(r[key] for r in relevant)
        v["months"]=[r["month"] for r in relevant]
        for mode in ("market","zone"):
            entered=sum(r[mode]["entered"] for r in relevant)
            closed=sum(r[mode]["closed"] for r in relevant)
            sumr=sum(r[mode]["sum_r_closed"] for r in relevant)
            v[mode]=dict(entered=entered,closed=closed,entry_rate=round(entered/v["signals"],6),
              tp1=sum(r[mode]["tp1"] for r in relevant),tp2=sum(r[mode]["tp2"] for r in relevant),
              sum_r=round(sumr,6),mean_r_closed=round(sumr/closed,6) if closed else None)
        groups[group]=v
    return dict(status="MONTHLY_EXNESS_SIGNAL_AND_ENTRY_DIAGNOSTIC_NOT_PORTFOLIO_BACKTEST",
       audited_months=months,missing_training_months=MISSING,
       untouched_holdout="2026-02 through 2026-11",
       fee_scenario="commission 3.50 USD/lot/side, slippage 0.02 USD/oz/side",
       no_news_filter_executed=True,does_not_establish_portfolio_profitability=True,
       early_2025_rounded_level_fallback_is_provisional=True,
       monthly=items,groups=groups)

def main():
    p=argparse.ArgumentParser();p.add_argument("--root",required=True);p.add_argument("--months",nargs="+",required=True);p.add_argument("--output",required=True)
    a=p.parse_args()
    out=aggregate(a.root,a.months)
    Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    Path(a.output).write_text(json.dumps(out,indent=2),encoding="utf8")
    print(json.dumps({k:v for k,v in out.items() if k!="monthly"},indent=2))
if __name__=="__main__":main()
