import unittest
from datetime import datetime,timezone
from research_manager import audit,directory,permitted_entries,REQUIRED_RISK
class ManagerTests(unittest.TestCase):
    def test_audit_negative_never_promotes(self):
        rows=[{"experiment_sequence":i+1,"candidate_id":str(i),
               "risk_policy":REQUIRED_RISK,"training_only":True,"strategy_approved":False,
               "candidate_result":{"profit_factor":0.7,"trades":20,
                   "net_closed_pnl_idr":-2000,"max_equity_drawdown_estimate":.11,
                   "halted_by_total_dd":True}} for i in range(12)]
        a=audit(1,rows)
        self.assertEqual(a["passed_training_gate_count"],0)
        self.assertFalse(a["strategy_approved"])
    def test_new_generation_cannot_erase_history(self):
        self.assertEqual(directory(1),"research/strategy_experiments_risk2_dailydd5")
        self.assertEqual(directory(2),"research/strategy_campaigns/generation_002")
        self.assertNotEqual(directory(1),directory(2))
    def test_generation_grammar_without_daily_gate(self):
        self.assertIn("trend_retest",permitted_entries(2))
        self.assertIn("trend_impulse",permitted_entries(3))
        self.assertIn("liquidity_sweep_reversal",permitted_entries(5))
        self.assertIn("volatility_squeeze_breakout",permitted_entries(5))
if __name__=="__main__":unittest.main()
