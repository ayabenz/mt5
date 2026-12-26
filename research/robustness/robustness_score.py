"""Conservative research-only score. Failed hard gates cannot be offset by score."""
import math

def finite(v):
    return type(v) in (int,float) and math.isfinite(v)

def clamp(v):
    return max(0.,min(1.,v))

def pf_score(v):
    return clamp((v-1)/.5) if finite(v) else 0.

def score(report):
    n=report["normal"]; sh=report["shadow"]; b=report["bootstrap"]
    folds=report["chronological_training_folds"]
    gates=dict(report["research_gates"])
    # No OOS or parameter stability evidence yet: no points for missing dimensions.
    components={
       "training":5*pf_score(n.get("profit_factor")),
       "chronological_consistency":15*sum(f.get("net_closed_pnl_idr",0)>0 for f in folds)/max(1,len(folds)),
       "drawdown_tail":20*clamp(1-n["max_equity_drawdown_estimate"]/.10) if not n["halted_by_total_dd"] else 0.,
       "cost_stress":10*min(pf_score(report["cost_stress"].get("profit_factor")),pf_score(report["delay_1min_and_cost_stress"].get("profit_factor"))),
       "bootstrap":15*clamp(1-b.get("probability_negative_return",1))*clamp(1-b.get("probability_closed_drawdown_ge_10pct",1)) if not b.get("insufficient_sample",True) else 0.,
       "walk_forward":None,
       "parameter_stability":None}
    gates["shadow_pf_gt_1"]=finite(sh.get("profit_factor")) and sh["profit_factor"]>1
    gates["bootstrap_sample_sufficient"]=not b.get("insufficient_sample",True)
    return {"score_out_of_100":round(sum(v for v in components.values() if v is not None),4),
        "components":components,"available_weight":65,
        "failed_gates":[k for k,v in gates.items() if not v],
        "research_only":True,"eligible_for_promotion":False,
        "independent_oos_available":False,
        "note":"Provisional ranking; missing dimensions receive no points; not probability of profit."}
