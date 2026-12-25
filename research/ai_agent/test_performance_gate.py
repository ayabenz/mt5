import unittest
from performance_gate import evaluate

class PerformanceTests(unittest.TestCase):
    def test_existing_baseline_rejected(self):
        sample={"metrics":[{"run_id":1,"arm_name":"baseline","metrics":{
            "profit_factor":0.60,"trades":53,"max_equity_drawdown_estimate":0.103}}]}
        result=evaluate(sample)
        self.assertFalse(result["strategy_approved"])
        self.assertFalse(result["arms"][0]["passes_numeric_targets"])
    def test_good_numeric_not_live_approved(self):
        sample={"metrics":[{"run_id":1,"arm_name":"baseline","metrics":{
            "profit_factor":1.7,"trades":500,"max_equity_drawdown_estimate":0.05}}]}
        result=evaluate(sample)
        self.assertTrue(result["arms"][0]["passes_numeric_targets"])
        self.assertFalse(result["arms"][0]["approved_for_live"])
        self.assertFalse(result["holdout_evaluated"])
    def test_missing_fields_fail_closed(self):
        result=evaluate({"metrics":[{"arm_name":"baseline","metrics":{}}]})
        self.assertFalse(result["arms"][0]["passes_numeric_targets"])
    def test_nonfinite_rejected(self):
        result=evaluate({"metrics":[{"arm_name":"baseline","metrics":{
            "profit_factor":float("nan"),"trades":500,"max_equity_drawdown_estimate":0.04}}]})
        self.assertFalse(result["arms"][0]["passes_numeric_targets"])
