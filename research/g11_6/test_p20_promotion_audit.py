import unittest
from research.g11_6.p20_promotion_audit import decision
from research.g11_6.p19_p20_validation import MONTHS

def checkpoint():
    return {"months":list(MONTHS),"monthly_raw_sha256":["a"*64]*len(MONTHS),
            "complete_training_window":True,"continuous_simulation":True,
            "approved":False,"orders_sent":0,"holdout_evaluated":False,
            "independent_validation":False,
            "state":{"trades":0,"minlot_reject":5352,"total_locked":False,"max_dd":0.}}
def folds():
    return {"folds":[{"abstained":True} for _ in range(4)],
            "folds_abstained":4,"strategy_approved":False,
            "independent_validation":False}
class P20Tests(unittest.TestCase):
    def test_full_training_zero_trades_never_promotes(self):
        r=decision(checkpoint(),folds())
        self.assertFalse(r["promote"])
        self.assertEqual(r["executed_trades"],0)
        self.assertIsNone(r["profit_factor"])
        self.assertIn("minimum_lot_exceeds_risk_budget",r["blockers"])
        self.assertFalse(r["independent_validation_permitted"])
        self.assertFalse(r["untouched_holdout_permitted"])
    def test_historical_news_and_mql_parity_always_block(self):
        r=decision(checkpoint(),folds(),{"account_currency":"IDR",
            "commission_measured":True,"margin_calculation_verified":True,
            "source_tick_vs_broker_quote_parity":True})
        self.assertIn("mql5_tick_signal_parity_unverified",r["blockers"])
        self.assertIn("historical_high_impact_USD_news_unverified",r["blockers"])
        self.assertFalse(r["promote"])
    def test_crossed_dataset_flags_raise(self):
        for key in ("holdout_evaluated","independent_validation","approved"):
            c=checkpoint();c[key]=True
            with self.assertRaises(ValueError):decision(c,folds())
    def test_missing_training_month_blocks(self):
        c=checkpoint();c["months"]=c["months"][:-1]
        self.assertIn("training_tick_coverage_incomplete",decision(c,folds())["blockers"])
if __name__=="__main__":unittest.main()
