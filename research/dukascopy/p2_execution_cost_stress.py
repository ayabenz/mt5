#!/usr/bin/env python3
"""P2: deterministic what-if execution cost stress, not a broker fee claim.

Consumes independently published MT5 sanitized annual deals. Historical base
net includes the costs in those deals. Adds assumed *incremental* costs only.
No MT5 fee settings are changed; do not call this an executed commission test.
"""
import argparse,csv,json,math,statistics
from collections import defaultdict
from pathlib import Path

YEARS=(2023,2024,2025,2026)
CASES=(
    {"name":"existing_reported_costs_only","extra_roundturn_commission_usd_per_lot":0.0,"extra_slippage_usd_per_oz_per_side":0.0},
    {"name":"seven_usd_roundturn_per_lot","extra_roundturn_commission_usd_per_lot":7.0,"extra_slippage_usd_per_oz_per_side":0.0},
    {"name":"seven_usd_plus_005_each_side","extra_roundturn_commission_usd_per_lot":7.0,"extra_slippage_usd_per_oz_per_side":0.05},
    {"name":"seven_usd_plus_010_each_side","extra_roundturn_commission_usd_per_lot":7.0,"extra_slippage_usd_per_oz_per_side":0.10},
)
def load(root,name):
    f=root/name
    if not f.is_file():raise ValueError(f"Missing {name}")
    return json.loads(f.read_text(encoding="utf-8-sig"))
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args()
    report={"status":"complete","source_years":list(YEARS),"source_run_id":52273203231,
            "base_costs_included_in_net":True,"broker_fee_schedule_verified":False,
            "broker_actual_slippage_verified":False,
            "contract_size_oz_per_lot_assumption":100.0,
            "contract_size_source":"inferred from reported price differences and closed P/L; not broker contract confirmation",
            "scenario_costs_are_incremental":True,"scenario_rows":[],"annual":[]}
    ledger=[]
    for year in YEARS:
        deal=load(a.input,f"year-{year}-deals.json")
        met=load(a.input,f"year-{year}-metrics.json")
        status=load(a.input,f"year-{year}-status.json")
        if deal.get("deal_section_found") is not True or status.get("account_currency")!="USD":
            raise ValueError(f"Invalid original-year account/transaction provenance {year}")
        raw=deal["deals"]
        inbound=[x for x in raw if x.get("direction")=="in"]
        out=[x for x in raw if x.get("direction") in ("out","out by","in/out")]
        if len(inbound)!=len(out) or len(out)!=int(status["total_trades"]):
            raise ValueError(f"Partial/multi-leg ledger not independently reconciled {year}; fail closed")
        for row in raw:
            if not all(k in row for k in ("volume","profit","commission","swap","price","direction")):
                raise ValueError("Incomplete deal row")
            if float(row["volume"])<=0:raise ValueError("Nonpositive deal volume")
        net=sum(float(x["profit"])+float(x["swap"])+float(x["commission"]) for x in raw)
        reported=float(str(met["metrics"]["total_net_profit"]).replace(",",""))
        if abs(net-reported)>0.03:
            raise ValueError(f"{year} P/L ledger mismatch {net} != {reported}")
        # Determine implied contract oz/lot from simple sequential nonpartial trades.
        implied=[]
        for incoming,outgoing in zip(inbound,out):
            if abs(float(incoming["volume"])-float(outgoing["volume"]))>1e-9:raise ValueError("Partial close unsupported")
            buy=incoming["type"].lower()=="buy"
            movement=(float(outgoing["price"])-float(incoming["price"]))*(1 if buy else -1)
            if abs(movement)>0.001:
                implied.append(float(outgoing["profit"])/(movement*float(outgoing["volume"])))
        if not implied or not (90<=statistics.median(implied)<=110):
            raise ValueError(f"Unverified contract size from realized entries/exits {year}")
        report["annual"].append({"year":year,"trades":len(out),"base_net_usd":round(net,2),
            "reported_commission_usd":round(sum(float(z["commission"]) for z in raw),2),
            "entry_and_exit_volume_lots":round(sum(float(z["volume"]) for z in raw),5),
            "implied_oz_per_lot_median":round(statistics.median(implied),3)})
        ledger.extend({"year":year,**r} for r in raw)
    total_volume=sum(float(x["volume"]) for x in ledger)
    total_net=sum(v["base_net_usd"] for v in report["annual"])
    for case in CASES:
        cost=total_volume*(case["extra_roundturn_commission_usd_per_lot"]/2+
                           case["extra_slippage_usd_per_oz_per_side"]*100)
        report["scenario_rows"].append({**case,"incremental_cost_usd":round(cost,2),
                 "net_after_incremental_cost_usd":round(total_net-cost,2),
                 "historical_execution_replayed":False})
    report["risk_note"]="Cost assumptions are *additional* to any already-recorded fee; cannot establish actual historical broker fills or slippage."
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(f"P2_EXECUTION_COST_STRESS_COMPLETE years=4 trades={sum(v['trades'] for v in report['annual'])} base_net={total_net:.2f} incremental_leg_volume_lots={total_volume:.3f}")
if __name__=="__main__":main()
