"""P19: retrospective TRAINING fold diagnostics from authenticated 28-month state.

Not a strategy selection protocol and not independent validation.
The entire training period was generated under one fixed configuration.
No holdout is accessed. All promotion gates abstain until broker/MQL parity,
news and an honest trained-only walk-forward selection protocol exist.
"""
import argparse,json,math
from datetime import datetime,timezone
from pathlib import Path
from research.g11_6.p19_p20_validation import MONTHS,FOLDS

def analyze(snapshot):
    if snapshot.get("months")!=list(MONTHS) or snapshot.get("complete_training_window") is not True:
        raise ValueError("P19 needs every training-month checkpoint, in order")
    hashes=snapshot.get("monthly_raw_sha256")
    if not isinstance(hashes,list) or len(hashes)!=len(MONTHS) or any(
        not isinstance(v,str) or len(v)!=64 or any(c not in "0123456789abcdef" for c in v) for v in hashes):
        raise ValueError("invalid monthly SHA256 attestation")
    if not(snapshot.get("continuous_simulation") is True and
           snapshot.get("training_only") is True and
           snapshot.get("orders_sent")==0 and
           snapshot.get("approved") is False and
           snapshot.get("independent_validation") is False and
           snapshot.get("holdout_evaluated") is False):
        raise ValueError("untrusted checkpoint or wrong data boundary")
    state=snapshot.get("state")
    trades=state.get("trade_log",[])
    if len(trades)!=state.get("trades"):
        raise ValueError("trade ledger and count do not reconcile")
    rows=[]
    for start,cutoff,end in FOLDS:
        # Trades entered before train/test boundary are not attributed
        # by exit-only date: strict entry AND exit in fold test window.
        t0=int(datetime.fromisoformat(cutoff).replace(tzinfo=timezone.utc).timestamp()*1000)
        t1=int(datetime.fromisoformat(end).replace(tzinfo=timezone.utc).timestamp()*1000)
        filtered=[]
        across=0
        for t in trades:
            entry,exit=t.get("entry_ms"),t.get("exit_ms")
            if not isinstance(entry,int) or not isinstance(exit,int) or entry>=exit:
                raise ValueError("invalid chronological trade")
            if t0<=entry<t1 and t0<=exit<t1:
                filtered.append(t)
            elif (entry<t0<=exit) or (entry<t1<=exit):
                across+=1
        profits=sum(max(float(t["pnl_idr"]),0.) for t in filtered)
        losses=-sum(min(float(t["pnl_idr"]),0.) for t in filtered)
        pf=(profits/losses) if losses>0 else None
        rows.append({"train_start":start,"selection_cutoff":cutoff,
            "retrospective_window_end":end,
            "fully_contained_trade_count":len(filtered),
            "boundary_crossing_excluded":across,
            "gross_profit_idr":round(profits,2),"gross_loss_idr":round(losses,2),
            "profit_factor":pf,
            "training_only":True,"strategy_selected_before_fold":False,
            "walk_forward_validated":False,"abstained":True,
            "blockers":["no_train-only_candidate_selection",
                        "broker_execution_parity_unverified",
                        "historical_news_missing",
                        "independent_MQL_event_parity_unverified"]})
    return {"schema":1,"kind":"train_only_retrospective_diagnostics",
        "months":len(MONTHS),"verified_source_hashes":len(hashes),
        "continuous_account_replay":True,
        "all_trades":len(trades),"peak_equity_dd_estimate":state["max_dd"],
        "total_equity_halt":state["total_locked"],
        "minlot_rejected":state["minlot_reject"],
        "folds":rows,
        "folds_abstained":sum(x["abstained"] for x in rows),
        "independent_validation":False,"holdout_evaluated":False,
        "strategy_approved":False,"orders_sent":0,
        "no_proven_edge":True,
        "warning":"Retrospective fold slices are NOT independent walk-forward validation or broker-equivalent results."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--checkpoint",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    result=analyze(json.loads(a.checkpoint.read_text()))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("P19_FOLDS_ABSTAIN",result["folds_abstained"],
          "trades",result["all_trades"],"minlot",result["minlot_rejected"],
          "max_dd_estimate",result["peak_equity_dd_estimate"])
if __name__=="__main__":main()
