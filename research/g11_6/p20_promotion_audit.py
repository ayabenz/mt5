"""P20 nontrading, training-only promotion decision from auditable P15/P17/P19.

This gate does NOT read validation or untouched holdout. A successful GitHub
workflow is never itself evidence that a strategy is deployable.
"""
import argparse,json
from pathlib import Path
from research.g11_6.p19_p20_validation import MONTHS

def decision(checkpoint, folds, demo_probe=None):
    blockers=[]
    if checkpoint.get("months")!=list(MONTHS) or not checkpoint.get("complete_training_window"):
        blockers.append("training_tick_coverage_incomplete")
    if checkpoint.get("continuous_simulation") is not True:
        blockers.append("continuous_tick_simulation_unverified")
    if checkpoint.get("approved") is not False or checkpoint.get("orders_sent")!=0:
        raise ValueError("trading or approval flag unexpectedly active")
    if checkpoint.get("holdout_evaluated") is not False or checkpoint.get("independent_validation") is not False:
        raise ValueError("protected evaluation dataset was accessed")
    state=checkpoint.get("state",{})
    trades=state.get("trades",0)
    if not isinstance(trades,int) or trades<0:
        raise ValueError("invalid count")
    if trades<300:
        blockers.append("insufficient_executed_trades")
    if trades==0:
        blockers.append("profit_factor_undefined_no_executed_trades")
        if state.get("minlot_reject",0):
            blockers.append("minimum_lot_exceeds_risk_budget")
    if state.get("total_locked") is not False or state.get("max_dd",1)>.10:
        blockers.append("equity_drawdown_policy_unverified_or_exceeded")
    if len(folds.get("folds",[]))!=4 or folds.get("folds_abstained")!=4:
        blockers.append("four_fold_training_abstention_incomplete")
    if folds.get("strategy_approved") is not False or folds.get("independent_validation") is not False:
        raise ValueError("fold audit violated protected evaluation scope")
    # Never approve using compile success / disconnected HFM terminal metadata.
    if not isinstance(demo_probe,dict):
        blockers.append("actual_broker_OrderCalcProfit_unavailable")
    elif (demo_probe.get("commission_measured") is not True or
          demo_probe.get("margin_calculation_verified") is not True or
          demo_probe.get("source_tick_vs_broker_quote_parity") is not True or
          not demo_probe.get("account_currency")):
        blockers.append("broker_profit_margin_cost_or_quote_parity_unverified")
    blockers.extend(("mql5_tick_signal_parity_unverified",
                     "historical_high_impact_USD_news_unverified",
                     "independent_walk_forward_training_selection_not_passed"))
    # The source data policy makes P20 independent validation contingent on
    # complete gates and an explicitly frozen candidate.
    return {
        "schema":1,"phase":"P20 training-only readiness",
        "source_months":len(checkpoint.get("months",[])),
        "source_tick_hashes":len(checkpoint.get("monthly_raw_sha256",[])),
        "executed_trades":trades,
        "minimum_lot_rejected":state.get("minlot_reject"),
        "equity_dd_estimate":state.get("max_dd"),
        "profit_factor":None,
        "folds_abstained":folds.get("folds_abstained"),
        "blockers":sorted(set(blockers)),
        "promote":False,"independent_validation_permitted":False,
        "untouched_holdout_permitted":False,
        "broker_orders_permitted":False,"orders_sent":0,
        "explanation":"Training evidence does not meet broker/risk/trade/independent-test gates."
    }

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--checkpoint",type=Path,required=True)
    ap.add_argument("--folds",type=Path,required=True)
    ap.add_argument("--demo-probe",type=Path)
    ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args()
    c=json.loads(a.checkpoint.read_text())
    f=json.loads(a.folds.read_text())
    d=json.loads(a.demo_probe.read_text()) if a.demo_probe else None
    result=decision(c,f,d)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("P20_NO_GO_TRAINING_EVIDENCE",
          "trades",result["executed_trades"],
          "minlot_rejected",result["minimum_lot_rejected"],
          "blockers",",".join(result["blockers"]))
if __name__=="__main__":main()
