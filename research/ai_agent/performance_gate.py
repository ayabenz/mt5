"""Training research gate. Diagnostic only; never approves a strategy for live trading."""
import json
import math
from pathlib import Path

LIMITS={"profit_factor":1.5,"trades":300,"max_equity_drawdown_estimate":0.10}

def numeric(value):
    return type(value) in (float,int) and math.isfinite(value)

def evaluate(evidence):
    arms=evidence.get("metrics",[])
    baseline=next((x for x in arms if x.get("arm_name")=="baseline"),None)
    summary=[]
    for entry in arms:
        metrics=entry.get("metrics",{})
        failures=[]
        for key,limit in LIMITS.items():
            v=metrics.get(key)
            if not numeric(v):
                failures.append(key+":missing")
            elif (v < limit if key!="max_equity_drawdown_estimate" else v > limit):
                failures.append(key+":threshold")
        if "news_filter_historical" not in metrics:
            failures.append("news_filter_historical:unverified")
        if "slippage_cost_verified" not in metrics:
            failures.append("slippage_cost_verified:unverified")
        pf=metrics.get("profit_factor")
        bpf=baseline["metrics"].get("profit_factor") if baseline else None
        pf_delta=pf-bpf if numeric(pf) and numeric(bpf) else None
        summary.append({"run_id":entry.get("run_id"),"arm":entry.get("arm_name"),
                        "passes_numeric_targets":not any(f.endswith(":threshold") or f.endswith(":missing") for f in failures),
                        "approved_for_live":False,
                        "profit_factor_delta_from_baseline":pf_delta,
                        "blockers":failures})
    return {"training_only":True,"validation_evaluated":False,"holdout_evaluated":False,
            "strategy_approved":False,"report_count":len(summary),"arms":summary,
            "caution":"Thresholds are not sufficient: costs, real ticks, historical news and OOS validation required."}

def main():
    output=Path("agent-output")
    source=json.loads((output/"evidence.json").read_text())
    audit=evaluate(source)
    (output/"performance-audit.json").write_text(json.dumps(audit,indent=2))
    print("Research gate: no automatic strategy promotion;",len(audit["arms"]),"arms reviewed")

if __name__=="__main__":
    main()
