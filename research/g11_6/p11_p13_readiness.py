"""P11/P12/P13 audit gate: explicit abstention until tick/backtest parity exists.

This intentionally does not rerun an M1 proxy Renko backtest and mislabel it
as tick validated. It never reads validation/holdout market data.
"""
import argparse,json
from pathlib import Path
from research.g11_6.p8_p10_risk_gate import promotion_gate

FROZEN_P0_RUN=51965763116
FROZEN_WF_RUN=51966100185

def assess(focused,robust,tick):
    if not focused.get("training_only") or not robust.get("training_only"):
        raise ValueError("training-only provenance absent")
    if focused.get("validation_evaluated") is not False or focused.get("holdout_evaluated") is not False:
        raise ValueError("independent dataset contamination")
    if robust.get("validation_evaluated") is not False or robust.get("holdout_evaluated") is not False:
        raise ValueError("robustness data contamination")
    rows=focused.get("results",[])
    folds=robust.get("walk_forward",[])
    if len(rows)!=25 or len(folds)!=4:
        raise ValueError("expected frozen P0 and P5 experiment set")
    if tick.get("orders_sent")!=0 or tick.get("sample_only") is not True:
        raise ValueError("invalid tick source provenance")
    # The historical tick sample is one day: cannot assert multi-year tick parity.
    # P6 compile is not a full MT5 bar-for-bar signal agreement test.
    evidence=dict(tick_parity=False,mql_parity=False,independent_validation=False,
                  historical_news=False,broker_parity=False)
    report=[]
    for row in rows:
        check=promotion_gate(row.get("primary"),**evidence)
        report.append({"candidate":row["name"],**check})
    return {"status":"BLOCKED_AWAITING_TICK_COVERAGE_AND_PARITY",
            "strategy_approved":False,"orders_permitted":False,
            "data_provenance":"verified Dukascopy training M1 plus one-day tick sample",
            "p0_run_id":FROZEN_P0_RUN,"p5_run_id":FROZEN_WF_RUN,
            "training_only":True,"validation_evaluated":False,
            "holdout_evaluated":False,
            "tick_sample_events":tick.get("tick_events"),
            "tick_sample_parity_confirmed":tick.get("parity_confirmed"),
            "four_fold_abstention":all(f.get("abstained") is True for f in folds),
            "candidate_checks":report,
            "accepted_for_p11_tick_rerun":False,
            "accepted_for_p12_walk_forward_rerun":False,
            "accepted_for_p13_broker_execution":False,
            "next_requirements":[
             "full training-window contiguous bid/ask tick coverage with authenticated SHA256",
             "causal signal replay and MQL5 tick/bar decision parity",
             "per-trade risk and execution reconciliation including 3pct daily and 10pct total DD",
             "locked training-only walk-forward on validated tick engine",
             "historical USD news source or explicit research-only exclusion",
             "independent validation only after strategy frozen; holdout untouched"]}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--focused",type=Path,required=True)
    p.add_argument("--robustness",type=Path,required=True)
    p.add_argument("--tick",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    out=assess(*[json.loads(f.read_text()) for f in (a.focused,a.robustness,a.tick)])
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    print("P11_P13_PROMOTION_GATE",out["status"],
          "approved",sum(q["approved"] for q in out["candidate_checks"]),
          "fold_abstained",out["four_fold_abstention"])
if __name__=="__main__":main()
