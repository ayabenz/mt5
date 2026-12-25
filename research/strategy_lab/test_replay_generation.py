import unittest
from replay_generation import equivalent,render_summary,evaluate_one
class ReplayTests(unittest.TestCase):
 def test_no_false_comparisons(self):
    self.assertTrue(equivalent(12,12))
    self.assertTrue(equivalent(1.25,1.250000001))
    self.assertFalse(equivalent(11,12))
    self.assertFalse(equivalent(True,1))
 def test_summary_provenance_and_shadow_disclaimer(self):
    data={"experiment_sequence":1,"candidate_id":"a"*20,
      "risk_replay_matches_historical":False,
      "replay_2pct":{"trades":2,"profit_factor":.6,"max_equity_drawdown_estimate":.11},
      "shadow_0_1pct":{"trades":20,"profit_factor":.9,"max_equity_drawdown_estimate":.03},
      "shadow_0_1pct_diagnosis":{"realized_r":{"mean":-.1}}}
    c,m=render_summary([data],5,"f"*64,{})
    self.assertEqual(c["historical_replay_mismatch_count"],1)
    self.assertFalse(c["strategy_approved"])
    self.assertTrue(c["shadow_execution_is_synthetic"])
    self.assertIn("NOT an EA approval",m)
if __name__=="__main__":unittest.main()
