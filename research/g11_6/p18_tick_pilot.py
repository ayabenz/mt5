"""P18: one-day technical-only diagnostic, not multiyear backtest."""
import argparse,json
from pathlib import Path
from research.g11_6.japanese_tick_parity import load_ticks
from research.g11_6.p15_p16_tick_backtest import ExecutionConfig,simulate_ticks
from research.g11_6.p18_japanese_signals import FROZEN_STRATEGIES,signals_by_strategy

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--ticks",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    ticks=load_ticks(a.ticks)
    if ticks.index.min().year!=2024 or ticks.index.max().year!=2024:
        raise ValueError("pilot limited to 2024 training day")
    config=ExecutionConfig(technical_only_no_news=True)
    result={"training_only":True,"pilot_day_only":True,
        "validation_evaluated":False,"holdout_evaluated":False,
        "approved":False,"data_first":ticks.index.min().isoformat(),
        "data_last":ticks.index.max().isoformat(),"tick_count":len(ticks),
        "execution_model":"next observed quote after signal, explicit bid/ask, no MT5 broker parity",
        "strategies":[]}
    for name in FROZEN_STRATEGIES:
        events=signals_by_strategy(ticks,name,config.brick_price)
        report=simulate_ticks(ticks,config,
          external_events=events if name!="renko_tick" else None)
        report.pop("event_ledger");report.pop("trade_ledger")
        result["strategies"].append({"name":name,"signal_count":len(events),
                                   "simulation":report})
        print("P18_TICK_PILOT",name,report["trades"],report["profit_factor"],report["rejected"],flush=True)
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("P18_NO_PROFIT_CLAIM",len(result["strategies"]))
if __name__=="__main__":main()
