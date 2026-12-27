import unittest
from research.g11_6.p17_broker_reconcile import reconcile

def fake():
    return {"source":"HFM Demo4 terminal symbol specification read-only","broker_session_connected":True,
      "symbol":"XAUUSD","orders_sent":0,"trading_approved":False,
      "account_currency":"IDR","quote_reference_kind":"synthetic_weekend_reference",
      "commission_measured":False,
      "volume_and_risk":{"minlot":.01,"vol_step":.01,"vol_max":100.,
       "tick_size":.01,"contract_oz":100.,
       "loss_buy_minlot":74000.,"loss_sell_minlot":74500.,
       "margin_buy_minlot":123.,"margin_sell_minlot":123.}}
class BrokerTests(unittest.TestCase):
    def test_synthetic_quote_not_certified(self):
        result=reconcile(fake())
        self.assertFalse(result["strategy_approved"])
        self.assertFalse(result["historical_broker_contract_parity_verified"])
        self.assertFalse(result["broker_ordercalcprofit_necessary_budget_test"])
        self.assertFalse(result["fresh_broker_quote_verified"])
        self.assertTrue(result["broker_spec_matches_model_assumptions"])
    def test_offline_broker_session_is_not_verified(self):
        data=fake();data["broker_session_connected"]=False
        data["loss_per_minlot_verified"]=False
        result=reconcile(data)
        self.assertFalse(result["profit_loss_verified"])
        self.assertFalse(result["broker_ordercalcprofit_necessary_budget_test"])
    def test_wrong_account_currency_not_converted(self):
        data=fake();data["account_currency"]="USD"
        result=reconcile(data)
        self.assertFalse(result["broker_spec_matches_model_assumptions"])
        self.assertFalse(result["broker_ordercalcprofit_necessary_budget_test"])
    def test_real_orders_and_bad_input_refused(self):
        data=fake();data["orders_sent"]=1
        with self.assertRaises(ValueError):reconcile(data)
        data=fake();data["loss_per_minlot_verified"]=True;data["volume_and_risk"]["loss_buy_minlot"]=-1
        with self.assertRaises(ValueError):reconcile(data)
if __name__=="__main__":unittest.main()
