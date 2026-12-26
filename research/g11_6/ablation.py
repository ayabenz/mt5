"""Fixed, training-only G11#6 ablation; never publishes to AI campaign."""
import copy
import json
from pathlib import Path
from strategy_lab import validate,candidate_id

SOURCE=Path("research/strategy_campaigns/generation_011/experiment_48600eb68ea8a6c6cc02.json")
BASE_ID="48600eb68ea8a6c6cc02"

def variants(base):
    def fresh(): return copy.deepcopy(base)
    def cmp(op,left,right): return {"op":op,"left":{"ref":left},"right":{"ref":right}}
    rows={"baseline":fresh()}
    a=fresh()
    # Contradictory comparisons disable SELL without changing BUY.
    a["sell_rule"]={"op":"and","args":[cmp("gt","close","close"),cmp("lt","close","close")]}
    rows["A_buy_only"]=a
    b=fresh()
    b["sell_rule"]["args"][1]["op"]="gt"
    b["sell_rule"]["args"][1]["right"]={"value":1.2}
    rows["B_sell_volume"]=b
    c=fresh()
    c["buy_rule"]["args"][0]=cmp("cross_up","close","donchian_high")
    rows["C_buy_breakout"]=c
    d=fresh()
    d["buy_rule"]["args"][2]=cmp("gt","fast","slow")
    d["sell_rule"]["args"][2]=cmp("lt","fast","slow")
    rows["D_trend_alignment"]=d
    e=copy.deepcopy(c)
    e["sell_rule"]["args"][1]=copy.deepcopy(b["sell_rule"]["args"][1])
    e["buy_rule"]["args"][2]=copy.deepcopy(d["buy_rule"]["args"][2])
    e["sell_rule"]["args"][2]=copy.deepcopy(d["sell_rule"]["args"][2])
    rows["E_combined"]=e
    return {k:validate(v) for k,v in rows.items()}

def phase2(base):
    """Predeclared one-factor tests around A; no holdout or automatic promotion."""
    a=variants(base)["A_buy_only"]
    rows={"A_buy_only":a}
    def add(name,change):
        c=copy.deepcopy(a)
        change(c)
        rows[name]=validate(c)
    def threshold(c,v):
        c["buy_rule"]["args"][1]["right"]={"value":v}
    def channel(c,n):
        for i in c["indicators"]:
            if i["kind"] in ("donchian_high","donchian_low"):i["period"]=n
    def align(c):
        c["buy_rule"]["args"][2]["op"]="gt"
    def regime(c,kind,period,op,value):
        c["indicators"].append({"id":"regime","kind":kind,"frame":"H1","period":period,"source":"close"})
        c["buy_rule"]["args"].append({"op":op,"left":{"ref":"regime"},"right":{"value":value}})
    add("F_buy_alignment",align)
    add("G_volume_1_0",lambda c:threshold(c,1.0))
    add("H_donchian_20",lambda c:channel(c,20))
    add("I_donchian_40",lambda c:channel(c,40))
    add("J_efficiency_H1",lambda c:regime(c,"efficiency_ratio",20,"gt",0.3))
    add("K_choppiness_H1",lambda c:regime(c,"choppiness",14,"lt",61.8))
    add("L_stop_1_5",lambda c:c["exit"].update(sl_atr=1.5))
    add("M_rr_2",lambda c:c["exit"].update(reward_risk=2.0))
    return rows

def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--phase',choices=('1','2'),default='1')
    phase=parser.parse_args().phase
    import hashlib
    import pandas as pd
    from strategy_lab import training_report,START,END
    original=json.loads(SOURCE.read_text())
    assert original["candidate_id"]==BASE_ID
    assert candidate_id(original["candidate"])==BASE_ID
    files=[Path(f"input/{year}.parquet") for year in (2023,2024,2025)]
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    if hashes!=original["data_sha256"]:
        raise ValueError("Training data differs from original G11#6")
    frame=pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    frame=frame.loc[(frame.index>=START)&(frame.index<END)]
    out=Path("g11-output");out.mkdir(exist_ok=True)
    lines=["# G11#6 isolated ablation","",
        "Training only; shadow is synthetic, not eligible for promotion.","",
        "| Variant | PF | Net IDR | DD | Trades | PF shadow | Shadow trades | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    def fmt(x):return "n/a" if x is None else f"{x:.4f}"
    candidates=(variants if phase=="1" else phase2)(original["candidate"])
    if len({candidate_id(c) for c in candidates.values()})!=len(candidates):
        raise ValueError("Duplicate candidate in phase")
    for name,candidate in candidates.items():
        r=training_report(frame,candidate,files)
        r["parent_candidate_id"]=BASE_ID
        r["variant"]=name
        r["phase"]=phase
        r["parent_variant"]="A_buy_only" if phase=="2" else "baseline"
        (out/(name+".json")).write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
        p=r["candidate_result"];s=r["low_risk_diagnostic"]["result"]
        if name=="baseline":
            old=original["candidate_result"]
            for key in ("profit_factor","net_closed_pnl_idr","max_equity_drawdown_estimate","trades"):
                if abs(p[key]-old[key])>1e-6:
                    raise ValueError("Baseline reproduction mismatch: "+key)
        if phase=="2" and name=="A_buy_only":
            if abs(p["profit_factor"]-1.4729301530252779)>1e-6 or abs(s["profit_factor"]-1.0990240585590325)>1e-6:
                raise ValueError("Phase 1 A reproduction mismatch")
        stress=r["execution_cost_stress"]["result"]
        years=r["independent_training_years"]
        vals=[p["profit_factor"],p["net_closed_pnl_idr"],p["max_equity_drawdown_estimate"],p["trades"],s["profit_factor"],s["trades"],stress["profit_factor"]]+[years[y]["profit_factor"] for y in ("2023","2024","2025")]
        lines.append("| "+name+" | "+" | ".join(map(fmt,vals))+" |")
        (out/"README.md").write_text("\n".join(lines)+"\n")
        print("G11_VARIANT",name,p["profit_factor"],s["profit_factor"],"trades",p["trades"],s["trades"],"dd",p["max_equity_drawdown_estimate"],"stress",stress["profit_factor"],"years",*[years[y]["profit_factor"] for y in ("2023","2024","2025")],flush=True)

if __name__=="__main__":
    main()
