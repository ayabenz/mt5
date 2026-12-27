"""Explain minimum-lot skips without weakening risk rules or changing capital.

The required equity is a diagnostic threshold, NOT a recommendation to
deposit more funds or relax trading risk. Broker specs remain hypothetical
until independently verified in MT5 via OrderCalcProfit.
"""
import argparse,json,math
from pathlib import Path
from research.g11_6.p15_p16_tick_backtest import ExecutionConfig

def budget_diagnostic(config):
    config.validate()
    distance=config.stop_bricks*config.brick_price+config.exit_slippage_price
    worst_stop_loss_usd_per_lot=(distance*config.contract_oz
                                 +2*config.commission_per_lot_side_usd)
    minimum_lot_loss_idr=(config.volume_min*worst_stop_loss_usd_per_lot
                           *config.fx_idr_per_usd)
    budget=config.starting_equity*config.risk_per_trade_pct/100
    required=minimum_lot_loss_idr/(config.risk_per_trade_pct/100)
    return {"technical_only_no_news":True,
            "broker_contract_verified":False,
            "risk_pct":config.risk_per_trade_pct,
            "min_lot":config.volume_min,
            "stop_price_distance":config.stop_bricks*config.brick_price,
            "exit_slippage_price":config.exit_slippage_price,
            "minimum_lot_loss_idr":round(minimum_lot_loss_idr,2),
            "risk_budget_idr":round(budget,2),
            "required_equity_for_min_lot_idr":math.ceil(required),
            "min_lot_eligible_under_config":budget+1.e-8>=minimum_lot_loss_idr,
            "recommend_deposit_or_raise_risk":False,
            "policy":"skip order if broker minimum lot exceeds risk budget",
            "warning":"Without actual broker OrderCalcProfit, this is a scenario diagnostic only."}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args()
    r=budget_diagnostic(ExecutionConfig(technical_only_no_news=True))
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(r,indent=2)+"\n")
    print("P16_BROKER_MINLOT_RESEARCH_ONLY",json.dumps(r))
if __name__=="__main__":main()
