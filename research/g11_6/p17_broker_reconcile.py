"""P17: reconcile read-only HFM demo OrderCalcProfit with frozen Python risk.

Never promote a strategy based on a current demo symbol probe.
Account balance, free margin, account numbers and login are not read or saved.
"""
import argparse,json,math
from pathlib import Path
from research.g11_6.p15_p16_tick_backtest import ExecutionConfig
from research.g11_6.p16_minlot_diagnostic import budget_diagnostic

def reconcile(probe,config=None):
    config=config or ExecutionConfig(technical_only_no_news=True)
    config.validate()
    if probe.get("orders_sent")!=0 or probe.get("trading_approved") is not False:
        raise ValueError("broker probe must be demonstrably nontrading")
    if probe.get("source")!="HFM Demo4 terminal symbol specification read-only":
        raise ValueError("unsupported risk probe source")
    if probe.get("symbol")!="XAUUSD":
        raise ValueError("symbol mismatch")
    risk=probe.get("volume_and_risk")
    if not isinstance(risk,dict):
        raise ValueError("missing broker risk")
    required=("minlot","vol_step","vol_max","tick_size","contract_oz",
              "loss_buy_minlot","loss_sell_minlot","margin_buy_minlot","margin_sell_minlot")
    vals={}
    for key in required:
        raw=risk.get(key)
        if type(raw) not in (int,float) or not math.isfinite(raw):
            raise ValueError("invalid broker field "+key)
        vals[key]=float(raw)
    if any(vals[k]<=0 for k in ("minlot","vol_step","vol_max","tick_size","contract_oz")):
        raise ValueError("nonpositive broker symbol specification")
    valid_profit=(probe.get("broker_session_connected") is True and
                  probe.get("loss_per_minlot_verified") is True and
                  vals["loss_buy_minlot"]>0 and vals["loss_sell_minlot"]>0)
    if probe.get("loss_per_minlot_verified") is True and not valid_profit:
        raise ValueError("broker probe claimed positive losses but provided invalid evidence")
    baseline=budget_diagnostic(config)
    account_currency=probe.get("account_currency")
    broker_worst=max(vals["loss_buy_minlot"],vals["loss_sell_minlot"]) if valid_profit else None
    equivalent=(account_currency=="IDR" and
        math.isclose(vals["minlot"],config.volume_min,abs_tol=1e-8) and
        math.isclose(vals["vol_step"],config.volume_step,abs_tol=1e-8) and
        math.isclose(vals["tick_size"],config.tick_size,abs_tol=1e-8) and
        math.isclose(vals["contract_oz"],config.contract_oz,rel_tol=1e-7))
    # Comparison is current broker vs assumed historical USD/IDR conversion.
    # Commission is not measured; even equivalent broker specs cannot prove
    # historical slippage or order execution parity.
    return {"schema":1,"symbol":"XAUUSD","broker_currency":account_currency,
        "broker_session_connected":probe.get("broker_session_connected") is True,
        "reference_kind":probe.get("quote_reference_kind"),
        "project_start_equity_idr":config.starting_equity,
        "project_risk_budget_1pct_idr":baseline["risk_budget_idr"],
        "python_estimated_minlot_loss_idr":baseline["minimum_lot_loss_idr"],
        "broker_ordercalcprofit_worst_minlot_loss_account_currency":broker_worst,
        "broker_ordercalcprofit_necessary_budget_test":(
            valid_profit and account_currency=="IDR" and broker_worst<=baseline["risk_budget_idr"]),
        "profit_loss_verified":valid_profit,
        "broker_spec_matches_model_assumptions":equivalent,
        "commission_measured":probe.get("commission_measured") is True,
        "broker_margin_verified":probe.get("margin_calculation_verified") is True,
        "broker_margin_error_codes":[probe.get("margin_buy_error_code"),probe.get("margin_sell_error_code")],
        "fresh_broker_quote_verified":probe.get("quote_reference_kind")=="fresh_demo_quote",
        "historical_broker_contract_parity_verified":False,
        "mql_event_and_fill_parity_verified":False,
        "strategy_approved":False,"orders_sent":0,
        "data_period":"current_demo_contract_only",
        "warning":"Current DEMO OrderCalcProfit is not proof of historical margin, commissions or live execution."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--probe",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    data=reconcile(json.loads(a.probe.read_text()))
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")
    print("P17_DEMO_BROKER_RECONCILED",json.dumps({
        "account_currency":data["broker_currency"],
        "broker_minlot_loss":data["broker_ordercalcprofit_worst_minlot_loss_account_currency"],
        "model_spec_matches":data["broker_spec_matches_model_assumptions"],
        "budget_necessary_test":data["broker_ordercalcprofit_necessary_budget_test"],
        "historical_parity":False,"trading_approved":False}))
if __name__=="__main__":main()
