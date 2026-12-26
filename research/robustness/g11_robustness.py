"""Isolated retrospective robustness checks. No validation/holdout or promotion."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from backtest_v3 import simulate
from strategy_lab import START,END,strategy_signals,candidate_id
from research.g11_6.ablation import SOURCE,BASE_ID,phase2
from robustness_score import score

def block_bootstrap(values, runs=1000, block=5, seed=1106):
    """Circular moving blocks of closed-trade R, not a broker execution model."""
    r=np.asarray(values,dtype=float)
    n=len(r)
    if runs<1 or block<1 or not np.isfinite(r).all():
        raise ValueError("Invalid bootstrap inputs")
    if n==0:
        return {"trades":0,"runs":0,"insufficient_sample":True}
    rng=np.random.default_rng(seed)
    block=min(block,n)
    idx=(rng.integers(0,n,size=(runs,(n+block-1)//block,1))+np.arange(block))%n
    samples=r[idx.reshape(runs,-1)[:,:n]]
    # Synthetic fixed fractional risk; no daily or total protection here.
    # These are close-to-close paths and omit intratrade adverse excursion.
    equity=np.cumprod(np.maximum(0,1+.02*samples),axis=1)
    equity=np.column_stack([np.ones(runs),equity])
    dd=(1-equity/np.maximum.accumulate(equity,axis=1)).max(axis=1)
    net=equity[:,-1]-1
    expectancy=samples.mean(axis=1)
    return {"trades":n,"runs":runs,"block":block,"seed":seed,
      "insufficient_sample":n<300,"synthetic_only":True,
      "probability_negative_return":float(np.mean(net<0)),
      "probability_closed_drawdown_ge_10pct":float(np.mean(dd>=.10)),
      "closed_drawdown_p95":float(np.quantile(dd,.95)),
      "mean_r_p05":float(np.quantile(expectancy,.05)),
      "mean_r_p50":float(np.quantile(expectancy,.50)),
      "mean_r_p95":float(np.quantile(expectancy,.95))}

def summary(r):
    return {k:r.get(k) for k in ("trades","profit_factor","net_closed_pnl_idr",
        "max_equity_drawdown_estimate","halted_by_total_dd","open_position_at_end")}

def prefix_check(frame,candidate,full,cut):
    """Truncate source at a clock boundary; compare all completed decisions."""
    pre=strategy_signals(frame.loc[frame.index<cut],candidate)
    expected=full.loc[full.index<=cut]
    actual=pre.loc[pre.index<=cut]
    pd.testing.assert_frame_equal(actual,expected,check_exact=False,rtol=1e-10,atol=1e-10)
    return len(actual)

def delayed_signals(frame,signals,minutes=1):
    # Do not carry a signal across missing quotes; preserve one signal per timestamp.
    s=signals.loc[signals.signal.ne(0)].copy()
    s.index=s.index+pd.Timedelta(minutes=minutes)
    return s.loc[s.index.isin(frame.index)]

def run_candidate(frame,c):
    signal=strategy_signals(frame,c)
    ex=c["exit"]
    normal=simulate(frame,signal,3.5,.05,exit_policy=ex)
    shadow=simulate(frame,signal,3.5,.05,risk=.001,diagnostic_only=True,include_trades=True,exit_policy=ex)
    stress=simulate(frame,signal,7,.10,exit_policy=ex)
    delayed=simulate(frame,delayed_signals(frame,signal),7,.10,exit_policy=ex)
    # Frozen candidate evaluated in disjoint 4-month chronological windows.
    # These are retrospective training slices, NOT independent walk-forward OOS.
    bounds=pd.date_range(START,END,freq="4MS")
    if bounds[-1]!=END:bounds=bounds.append(pd.DatetimeIndex([END]))
    folds=[]
    for lo,hi in zip(bounds[:-1],bounds[1:]):
        part=frame.loc[(frame.index>=lo)&(frame.index<hi)]
        sig=signal.loc[(signal.index>=lo)&(signal.index<hi)]
        if part.empty:raise ValueError("Empty chronological fold")
        folds.append({"start":str(lo.date()),"end_exclusive":str(hi.date()),
            **summary(simulate(part,sig,3.5,.05,exit_policy=ex))})
    counts=[prefix_check(frame,c,signal,pd.Timestamp(t,tz="UTC")) for t in ("2024-01-01","2025-01-01")]
    boot=block_bootstrap([t["realized_r_multiple"] for t in shadow["trade_ledger"]])
    positive=sum((f["net_closed_pnl_idr"] or 0)>0 for f in folds)
    gates={"primary_pf_ge_1_5":(normal["profit_factor"] or 0)>=1.5,
        "primary_dd_le_10pct":normal["max_equity_drawdown_estimate"]<=.10 and not normal["halted_by_total_dd"],
        "primary_trades_ge_300":normal["trades"]>=300,
        "shadow_sample_ge_300":shadow["trades"]>=300,
        "prefix_stability":True}
    return {"candidate_id":candidate_id(c),"training_only":True,
        "validation_evaluated":False,"holdout_evaluated":False,"strategy_approved":False,
        "normal":summary(normal),"shadow":summary(shadow),"cost_stress":summary(stress),
        "delay_1min_and_cost_stress":summary(delayed),"chronological_training_folds":folds,
        "positive_folds":positive,"prefix_decisions_checked":counts,
        "bootstrap":boot,"research_gates":gates,"eligible_for_promotion":False}

def main():
    original=json.loads(SOURCE.read_text())
    if candidate_id(original["candidate"])!=BASE_ID:raise ValueError("Baseline mismatch")
    files=[Path(f"input/{y}.parquet") for y in (2023,2024,2025)]
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    if hashes!=original["data_sha256"]:raise ValueError("Training data changed")
    frame=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    frame=frame.loc[(frame.index>=START)&(frame.index<END)]
    if frame.empty or frame.index.has_duplicates or len(frame)<500000:raise ValueError("Invalid training data")
    candidates=phase2(original["candidate"])
    out=Path("robustness-output");out.mkdir(exist_ok=True)
    rows=[]
    lines=["# G11#6 robustness — retrospective training only","",
           "No independent validation, holdout, tick parity or promotion. Bootstrap uses synthetic closed R paths; low sample estimates are unreliable.","",
           "| Candidate | PF | Trades | DD | Shadow PF | Shadow trades | Delay+stress PF | Positive folds | Bootstrap loss probability | Bootstrap DD p95 | Score /100 |",
           "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    def fmt(v):return "n/a" if v is None else f"{v:.4f}"
    for name,c in candidates.items():
        r=run_candidate(frame,c)
        r.update(name=name,data_sha256=hashes)
        r["robustness_score"]=score(r)
        rows.append(r)
        (out/(name+".json")).write_text(json.dumps(r,allow_nan=False,indent=2)+"\n")
        b=r["bootstrap"];n=r["normal"];s=r["shadow"]
        vals=[n["profit_factor"],n["trades"],n["max_equity_drawdown_estimate"],s["profit_factor"],s["trades"],r["delay_1min_and_cost_stress"]["profit_factor"],r["positive_folds"],b.get("probability_negative_return"),b.get("closed_drawdown_p95"),r["robustness_score"]["score_out_of_100"]]
        lines.append("| "+name+" | "+" | ".join(map(fmt,vals))+" |")
        (out/"README.md").write_text("\n".join(lines)+"\n")
        (out/"summary.json").write_text(json.dumps(rows,allow_nan=False,indent=2)+"\n")
        print("ROBUSTNESS",name,json.dumps({"normal":n,"shadow":s,"delay":r["delay_1min_and_cost_stress"],"bootstrap":b,"positive_folds":r["positive_folds"],"gates":r["research_gates"],"score":r["robustness_score"]},allow_nan=False),flush=True)

if __name__=="__main__":main()
