"""P9 matched-trade and execution-cost diagnostics from prior focused artifacts.

Comparing different trade populations is NOT a causal transaction-cost test.
We only compare matching (entry timestamp, direction) trade keys and explicitly
report differences in exits, position size and population coverage.
"""
import argparse,json
from pathlib import Path
import pandas as pd

def load_ledger(path):
    if path.stat().st_size==0:
        return pd.DataFrame({"entry":pd.Series(dtype=str),"exit":pd.Series(dtype=str),
            "direction":pd.Series(dtype="int64"),"lot":pd.Series(dtype="float64"),
            "pnl_idr":pd.Series(dtype="float64"),"reason":pd.Series(dtype=str)})
    d=pd.read_csv(path)
    required={"entry","exit","direction","lot","pnl_idr","reason"}
    if not required.issubset(d.columns):
        raise ValueError(f"Missing ledger fields: {sorted(required-set(d.columns))}")
    if d[["entry","direction"]].duplicated().any():
        raise ValueError("ambiguous duplicated entry+direction keys")
    if not d.direction.isin([-1,1]).all():
        raise ValueError("invalid directions")
    if (d.lot<=0).any() or d[["lot","pnl_idr"]].isna().any().any():
        raise ValueError("invalid lots or pnl")
    return d

def reconcile(primary,stress):
    keys=["entry","direction"]
    p=primary.rename(columns={k:k+"_primary" for k in ("exit","lot","pnl_idr","reason")})
    s=stress.rename(columns={k:k+"_stress" for k in ("exit","lot","pnl_idr","reason")})
    merged=p.merge(s,on=keys,how="outer",indicator=True,validate="one_to_one")
    matched=merged.loc[merged._merge=="both"].copy()
    same_exit=matched.exit_primary.eq(matched.exit_stress)
    same_lot=(matched.lot_primary-matched.lot_stress).abs().le(1e-9)
    strictly_matched=matched.loc[same_exit&same_lot].copy()
    if len(strictly_matched):
        strictly_matched["stress_minus_primary_pnl_idr"]=(
            strictly_matched.pnl_idr_stress-strictly_matched.pnl_idr_primary)
    return {"primary_trades":len(primary),"stress_trades":len(stress),
        "matched_entries":len(matched),
        "same_entry_exit_and_lot":len(strictly_matched),
        "different_exit_count":int((~same_exit).sum()),
        "different_lot_count":int((~same_lot).sum()),
        "primary_only":int((merged._merge=="left_only").sum()),
        "stress_only":int((merged._merge=="right_only").sum()),
        "strictly_matched_stress_minus_primary_idr":round(float(
            strictly_matched.stress_minus_primary_pnl_idr.sum()),2),
        "strictly_matched_mean_delta_idr":round(float(
            strictly_matched.stress_minus_primary_pnl_idr.mean()),2) if len(strictly_matched) else None,
        "cost_effect_isolated":False,
        "warning":"Scenarios can change entry population and position sizing; even strictly matched P&L includes spread/slippage/fill-model effects.",
        "diagnostic_only":True},strictly_matched

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--artifact-directory",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    directory=a.artifact_directory
    rows=[]
    for primary_path in sorted(directory.glob("*_primary_trades.csv")):
        prefix=primary_path.name[:-len("_primary_trades.csv")]
        stress_path=directory/(prefix+"_stress_trades.csv")
        if not stress_path.exists():
            raise FileNotFoundError(stress_path)
        result,matched=reconcile(load_ledger(primary_path),load_ledger(stress_path))
        result["candidate"]=prefix
        rows.append(result)
        matched.to_csv(a.out/(prefix+"_matched.csv"),index=False)
    if len(rows)!=25:
        raise ValueError(f"Expected 25 frozen configurations, got {len(rows)}")
    (a.out/"matched_cost_report.json").write_text(json.dumps({
        "source":"P0-P2 immutable GitHub Actions artifact",
        "report_kind":"matched_trade_diagnostic",
        "independent_validation":False,"cost_effect_isolated":False,
        "configurations":rows},indent=2,allow_nan=False)+"\n")
    print("P9_MATCHED_LEDGER_AUDIT",json.dumps({
        "cases":len(rows),
        "matched_entry_total":sum(x["matched_entries"] for x in rows),
        "strict_matched_total":sum(x["same_entry_exit_and_lot"] for x in rows),
        "differing_exit_total":sum(x["different_exit_count"] for x in rows),
        "cost_isolation":False},allow_nan=False))
if __name__=="__main__":main()
