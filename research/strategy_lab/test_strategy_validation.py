import unittest
from strategy_validation import training_gate,verify_frozen,RISK
from strategy_lab import candidate_id,validate
C={"entry":"trend_retest","rsi_floor_buy":52,"rsi_ceiling_buy":70,
   "rsi_floor_sell":30,"rsi_ceiling_sell":48,
   "min_body":0,"min_relative_volume":0,"min_trend_atr":0}
def result():
    return {"profit_factor":1.6,"max_equity_drawdown_estimate":.07,
            "net_closed_pnl_idr":10000,"trades":320,"halted_by_total_dd":False}
class ValidationTests(unittest.TestCase):
    def test_training_gate_strict(self):
        self.assertTrue(training_gate(result()))
        for k,v in (("profit_factor",1.4),("trades",299),
                    ("max_equity_drawdown_estimate",.101),("net_closed_pnl_idr",-1),
                    ("halted_by_total_dd",True)):
            r=result();r[k]=v
            self.assertFalse(training_gate(r))
    def test_freeze_does_not_allow_holdout_selection(self):
        c=validate(C)
        src={"candidate":c,"candidate_id":candidate_id(c),
             "strategy_approved":False,"training_only":True,"risk_policy":RISK,
             "training_start":"2023-01-01","training_end_exclusive":"2025-05-01",
             "candidate_result":result()}
        self.assertEqual(verify_frozen(src),c)
        src["risk_policy"]={"risk_per_trade_pct":3}
        with self.assertRaises(ValueError):verify_frozen(src)
if __name__=="__main__":unittest.main()
