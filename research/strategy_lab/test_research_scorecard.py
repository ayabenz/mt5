import unittest
from research_scorecard import scorecard
def record():
    return {"candidate_result":{"trades":320,"profit_factor":1.6,
        "net_closed_pnl_idr":100,"max_equity_drawdown_estimate":.07,
        "halted_by_total_dd":False},
      "low_risk_diagnostic":{"result":{"trades":500,"profit_factor":.4},
          "diagnosis":{"realized_r":{"mean":-.2}}},
      "execution_cost_stress":{"result":{"profit_factor":1.1}},
      "independent_training_years":{
          "2023":{"trades":110,"profit_factor":1.2,"net_closed_pnl_idr":100},
          "2024":{"trades":110,"profit_factor":1.2,"net_closed_pnl_idr":100},
          "2025":{"trades":100,"profit_factor":1.1,"net_closed_pnl_idr":100}}}
class ResearchEvaluationTests(unittest.TestCase):
 def test_only_primary_can_open_validation_gate(self):
    x=record()
    c=scorecard(x)
    self.assertTrue(c["eligible_for_independent_validation"])
    self.assertTrue(c["shadow_diagnostic_only"]["not_for_promotion"])
    x["candidate_result"]["profit_factor"]=.5
    x["low_risk_diagnostic"]["result"]["profit_factor"]=25
    self.assertFalse(scorecard(x)["eligible_for_independent_validation"])
 def test_training_years_and_cost_are_descriptive(self):
    c=scorecard(record())
    self.assertTrue(c["all_three_years_positive"])
    self.assertTrue(c["execution_cost_stress"]["worse_pf_than_primary"])
    self.assertFalse(c["independent_validation_evaluated"])
    self.assertFalse(c["holdout_evaluated"])
 def test_missing_fields_fail_closed(self):
    c=scorecard({"candidate_result":{"trades":25}})
    self.assertFalse(c["eligible_for_independent_validation"])
    self.assertFalse(c["all_three_years_positive"])
if __name__=="__main__":unittest.main()
