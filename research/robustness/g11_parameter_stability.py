"""Frozen parameter-neighborhood test around G11#6 BUY-only.

This is an explanatory sensitivity study on existing training ONLY.
No optimizer, no parameter promotion, no validation/holdout access.
"""
import copy
import hashlib
import json
from pathlib import Path

import pandas as pd

from backtest_v3 import simulate
from strategy_lab import START,END,candidate_id,validate,strategy_signals
from research.g11_6.ablation import SOURCE,BASE_ID,variants

CHANNELS=(20,30,40)
VOLUME_THRESHOLDS=(1.0,1.2,1.4)
MIN_SHADOW_TRADES=300

def neighbor(base,channel,volume):
    if channel not in CHANNELS or volume not in VOLUME_THRESHOLDS:
        raise ValueError("Not a pre-registered neighborhood")
    c=copy.deepcopy(base)
    for indicator in c["indicators"]:
        if indicator["kind"] in ("donchian_high","donchian_low"):
            indicator["period"]=channel
    c["buy_rule"]["args"][1]["right"]={"value":volume}
    return validate(c)

def neighborhood(base):
    return {(channel,vol):neighbor(base,channel,vol)
        for channel in CHANNELS for vol in VOLUME_THRESHOLDS}

def aggregate(results):
    """No robustness credit from tiny hand-picked samples."""
    rows=list(results.values())
    valid=[r for r in rows if r["shadow_trades"]>=MIN_SHADOW_TRADES]
    positive=sum(r["shadow_pf"]>1 for r in valid)
    return {"total_cells":len(rows),"cells_with_300_shadow_trades":len(valid),
        "positive_adequate_sample_cells":positive,
        "positive_fraction_among_adequate":positive/len(valid) if valid else None,
        "parameter_stability_credit":False if len(valid)<len(rows) else positive>=7,
        "not_approved_for_trading":True,
        "lookahead_checked_elsewhere":True,
        "training_only":True}

def main():
    report=json.loads(SOURCE.read_text())
    if candidate_id(report["candidate"])!=BASE_ID:raise ValueError("Original strategy changed")
    files=[Path(f"input/{y}.parquet") for y in (2023,2024,2025)]
    digest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    if digest!=report["data_sha256"]:raise ValueError("Different market shards")
    frame=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    frame=frame.loc[(frame.index>=START)&(frame.index<END)]
    if len(frame)<500000 or frame.index.has_duplicates:raise ValueError("Invalid market data")
    base=variants(report["candidate"])["A_buy_only"]
    rows={}
    for (n,vol),candidate in neighborhood(base).items():
        signals=strategy_signals(frame,candidate)
        shadow=simulate(frame,signals,3.5,.05,
            risk=.001,diagnostic_only=True,exit_policy=candidate["exit"])
        rows[f"D{n}_V{vol:.1f}"]={
            "candidate_id":candidate_id(candidate),
            "donchian_period":n,"minimum_volume_ratio":vol,
            "shadow_trades":shadow["trades"],
            "shadow_pf":shadow["profit_factor"],
            "shadow_net_idr":shadow["net_closed_pnl_idr"],
            "shadow_dd":shadow["max_equity_drawdown_estimate"],
            "shadow_synthetic_fractional_lots":True,
            "sample_sufficient":shadow["trades"]>=MIN_SHADOW_TRADES}
        print("PARAM_NEIGHBOR",n,vol,shadow["trades"],shadow["profit_factor"],flush=True)
    result={"base_candidate_id":candidate_id(base),
        "source_candidate_id":BASE_ID,"data_sha256":digest,
        "training_start":str(START.date()),"training_end_exclusive":str(END.date()),
        "validation_evaluated":False,"holdout_evaluated":False,
        "strategy_approved":False,"grid":rows,"assessment":aggregate(rows)}
    target=Path("parameter-output");target.mkdir(exist_ok=True)
    (target/"report.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    doc=["# G11#6 BUY-only parameter neighborhood",
      "","Training-only synthetic 0.1% shadow diagnostics; no broker parity and no strategy promotion.","",
      "| Donchian | Min volume ratio | PF shadow | Trades shadow | DD shadow | Sufficient sample |",
      "|---:|---:|---:|---:|---:|---|"]
    for value in rows.values():
        doc.append(f"| {value['donchian_period']} | {value['minimum_volume_ratio']:.1f} | "+
            f"{value['shadow_pf']:.4f} | {value['shadow_trades']} | "+
            f"{value['shadow_dd']*100:.2f}% | {value['sample_sufficient']} |")
    doc+=["",f"Sample-adequate cells: {result['assessment']['cells_with_300_shadow_trades']}/9.",
        "Low trade counts cannot establish a stable performance plateau."]
    (target/"README.md").write_text("\n".join(doc)+"\n")
    print("PARAM_SUMMARY",json.dumps(result["assessment"],sort_keys=True))

if __name__=="__main__":main()
