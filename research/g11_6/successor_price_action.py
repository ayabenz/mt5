"""G11#6 successor exploration: predeclared non-EMA-crossover price action.

Independent entry hypotheses on frozen 2023-Apr2025 training data.
No validation/holdout, automatic candidate promotion, or changes to EA.
Retains the original SL=2 ATR and RR=2.5, risk circuit breakers and
executable 0.01 minimum lots for primary; 0.1% shadow is synthetic only.
"""
import hashlib
import json
from pathlib import Path
import pandas as pd

from backtest_v3 import simulate
from strategy_lab import START,END,validate,candidate_id,strategy_signals
from research.g11_6.ablation import SOURCE,BASE_ID,variants

KINDS=(("sweep","sweep_bull_reversal","sweep_bear_reversal"),
       ("fvg_retest","fvg_bull_retest","fvg_bear_retest"),
       ("structure_break","structure_break_up","structure_break_down"))

def reference(name):return {"ref":name}
def numeric(x):return {"value":x}
def rule(op,left,right):return {"op":op,"left":reference(left),"right":reference(right) if isinstance(right,str) else numeric(right)}
def and_rules(*items):return {"op":"and","args":list(items)}

def successors(original):
    # Start with a frozen existing baseline for faithful side-by-side comparison.
    baseline=variants(original)["A_buy_only"]
    proposals={"A_buy_only":baseline}
    for label,bull,bear in KINDS:
        for trend in (False,True):
            indicators=[
                {"id":"buy_pattern","kind":bull,"frame":"M5","period":20,"source":"close"},
                {"id":"sell_pattern","kind":bear,"frame":"M5","period":20,"source":"close"}]
            if trend:
                indicators.append({"id":"trend_h1","kind":"ema","frame":"H1","period":50,"source":"close"})
            # Closed M5 pattern events; H1 alignment only after H1 closes.
            buy=rule("gt","buy_pattern",0.5)
            sell=rule("gt","sell_pattern",0.5)
            if trend:
                buy=and_rules(buy,rule("gt","close","trend_h1"))
                sell=and_rules(sell,rule("lt","close","trend_h1"))
            c={"entry":"expression_v1","indicators":indicators,"buy_rule":buy,
               "sell_rule":sell,"exit":{"sl_atr":2.0,"reward_risk":2.5}}
            proposals[label+("_h1_trend" if trend else "_raw")]=validate(c)
    if len(proposals)!=7 or len({candidate_id(x) for x in proposals.values()})!=7:
        raise ValueError("Duplicate hypothesis or missing candidate")
    return proposals

def main():
    source=json.loads(SOURCE.read_text())
    if candidate_id(source["candidate"])!=BASE_ID:
        raise ValueError("Frozen G11#6 source differs")
    files=[Path(f"input/{y}.parquet") for y in (2023,2024,2025)]
    digests={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    if digests!=source["data_sha256"]:raise ValueError("Market data hash changed")
    data=pd.concat([pd.read_parquet(f) for f in files]).sort_index()
    data=data.loc[(data.index>=START)&(data.index<END)]
    if len(data)<500000 or data.index.has_duplicates or data.index.tz is None:
        raise ValueError("Invalid training-only data")
    out=Path("successor-output");out.mkdir(exist_ok=True)
    docs=["# G11#6 alternative price-action entry hypotheses","",
        "Training-only exploratory bar proxy; no independent proof or strategy promotion.",
        "Primary: executable 0.01 min lot with 2% frozen diagnostic baseline risk.",
        "Shadow: non-executable fractional lot at 0.1% risk, stops disabled for diagnosis.",
        "Broker real-tick parity and historical news not modeled.","",
        "| Hypothesis | Signal candles | Primary trades | PF primary | DD primary | Halt | Shadow trades | PF shadow | Stress PF |",
        "|---|---:|---:|---:|---:|---|---:|---:|---:|"]
    rows=[]
    for name,c in successors(source["candidate"]).items():
        decision=strategy_signals(data,c)
        n_signal=int(decision.signal.ne(0).sum())
        standard=simulate(data,decision,3.5,.05,exit_policy=c["exit"])
        shadow=simulate(data,decision,3.5,.05,risk=.001,diagnostic_only=True,exit_policy=c["exit"])
        stress=simulate(data,decision,7,.10,exit_policy=c["exit"])
        fields=("trades","profit_factor","net_closed_pnl_idr","max_equity_drawdown_estimate","halted_by_total_dd")
        record={"name":name,"candidate_id":candidate_id(c),"candidate":c,
           "signals":n_signal,
           "primary":{k:standard.get(k) for k in fields},
           "shadow":{k:shadow.get(k) for k in fields},
           "stress":{k:stress.get(k) for k in fields},
           "training_only":True,"validation_evaluated":False,"holdout_evaluated":False,
           "approved":False,"eligible_for_promotion":False,
           "sample_sufficient":standard["trades"]>=300 and shadow["trades"]>=300}
        if name=="A_buy_only" and (standard["trades"]!=14 or
                abs(standard["profit_factor"]-1.4729301530252779)>1e-6):
            raise ValueError("Original G11#6 A baseline failed reproducibility")
        rows.append(record)
        (out/(name+".json")).write_text(json.dumps(record,indent=2,allow_nan=False)+"\n")
        values=[name,n_signal,standard["trades"],standard["profit_factor"],
          standard["max_equity_drawdown_estimate"],standard["halted_by_total_dd"],
          shadow["trades"],shadow["profit_factor"],stress["profit_factor"]]
        docs.append("| "+" | ".join(str(round(v,4)) if isinstance(v,float) else str(v) for v in values)+" |")
        (out/"README.md").write_text("\n".join(docs)+"\n")
        print("SUCCESSOR",name,json.dumps({k:v for k,v in record.items() if k!="candidate"},allow_nan=False),flush=True)
    summary={"training_only":True,"validation_evaluated":False,
             "holdout_evaluated":False,"approved":False,"data_sha256":digests,
             "multiple_testing_warning":True,"results":rows}
    (out/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main()
