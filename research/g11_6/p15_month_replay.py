"""Reproduce one archived training month from verified Dukascopy ticks.

Not a multi-year backtest: account/capital state is reset each month.
Reports MUST NOT be aggregated as a continuous-equity walk-forward.
"""
import argparse,gzip,hashlib,json,tempfile
from dataclasses import replace
from pathlib import Path
from research.g11_6.p14_tick_archive import inspect_csv,validate_month
from research.g11_6.japanese_tick_parity import load_ticks
from research.g11_6.p15_p16_tick_backtest import ExecutionConfig,simulate_ticks
from research.g11_6.p18_japanese_signals import FROZEN_STRATEGIES,signals_by_strategy

def replay(gz_path,manifest_path):
    manifest=json.loads(Path(manifest_path).read_text())
    month=manifest.get("month")
    validate_month(month)
    with tempfile.TemporaryDirectory() as d:
        csv=Path(d)/"ticks.csv"
        hasher=hashlib.sha256()
        with gzip.open(gz_path,"rb") as source,open(csv,"wb") as out:
            while chunk:=source.read(1024*1024):
                hasher.update(chunk);out.write(chunk)
        if manifest.get("raw_sha256")!=hasher.hexdigest():
            raise ValueError("raw decompressed SHA256 mismatch")
        check=inspect_csv(csv,month)
        for key in ("ticks","first_tick","last_tick","raw_sha256"):
            if check[key]!=manifest.get(key):
                raise ValueError(f"monthly manifest mismatch: {key}")
        ticks=load_ticks(csv)
        config=ExecutionConfig(technical_only_no_news=True)
        results=[]
        for name in FROZEN_STRATEGIES:
            events=signals_by_strategy(ticks,name,config.brick_price)
            r=simulate_ticks(ticks,config,external_events=events if name!="renko_tick" else None)
            r.pop("trade_ledger");r.pop("event_ledger")
            # Separate sensitivity diagnostic only. Higher hypothetical equity
            # tests whether minimum-lot censoring conceals signal quality;
            # it does not recommend depositing money or changing risk limits.
            alt=simulate_ticks(ticks,replace(config,starting_equity=10_000_000.),
                external_events=events if name!="renko_tick" else None)
            alt.pop("trade_ledger");alt.pop("event_ledger")
            results.append({"name":name,"signal_count":len(events),"model":r,
                "hypothetical_equity_10m_diagnostic":alt,
                "hypothetical_diagnostic_excluded_from_selection":True})
    return {"schema":1,"training_month":month,"training_only":True,
            "data_sha256":manifest["raw_sha256"],"tick_count":manifest["ticks"],
            "monthly_isolated_capital":True,
            "hypothetical_equity_sensitivity_not_recommendation":True,
            "not_continuous_walk_forward":True,"broker_parity":False,
            "historical_usd_news_included":False,"strategy_approved":False,
            "results":results}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--ticks-gzip",type=Path,required=True)
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    out=replay(a.ticks_gzip,a.manifest)
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    for result in out["results"]:
        m=result["model"]
        print("P15_MONTH_REPLAY",out["training_month"],result["name"],
              "trades",m["trades"],"PF",m["profit_factor"],
              "DD",m["max_equity_drawdown_estimate"],
              "minlot_rejections",m["rejected"]["minlot"],flush=True)
        d=result["hypothetical_equity_10m_diagnostic"]
        print("P15_HYPOTHETICAL_EQUITY_DIAGNOSTIC",
              out["training_month"],result["name"],
              "trades",d["trades"],"PF",d["profit_factor"],
              "DD",d["max_equity_drawdown_estimate"],
              "minlot_rejections",d["rejected"]["minlot"],flush=True)
if __name__=="__main__":main()
