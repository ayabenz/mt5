import unittest
from research.g11_6.p19_training_fold_audit import analyze
from research.g11_6.p19_p20_validation import MONTHS

def fixture():
    return {"schema":1,"months":list(MONTHS),
      "monthly_raw_sha256":["a"*64]*len(MONTHS),
      "complete_training_window":True,"continuous_simulation":True,
      "training_only":True,"orders_sent":0,"approved":False,
      "independent_validation":False,"holdout_evaluated":False,
      "state":{"trades":1,"max_dd":0.05,"total_locked":False,
        "minlot_reject":20,"trade_log":[{
        "entry_ms":1704067200000,"exit_ms":1704067260000,
        "side":1,"lot":.01,"pnl_idr":5.,"reason":"take"}]}}
class GateTests(unittest.TestCase):
    def test_all_folds_remain_abstained(self):
        result=analyze(fixture())
        self.assertEqual(result["folds_abstained"],4)
        self.assertFalse(result["strategy_approved"])
        self.assertFalse(result["holdout_evaluated"])
        self.assertEqual(result["all_trades"],1)
        self.assertTrue(all(x["walk_forward_validated"] is False for x in result["folds"]))
    def test_incomplete_months_rejected(self):
        x=fixture()
        x["months"]=x["months"][:-1]
        with self.assertRaises(ValueError):analyze(x)
    def test_unverified_trade_ledger_rejected(self):
        x=fixture()
        x["state"]["trades"]=2
        with self.assertRaises(ValueError):analyze(x)
    def test_novel_out_of_sample_or_approval_rejected(self):
        for field,value in [("approved",True),("holdout_evaluated",True),
                            ("independent_validation",True),("orders_sent",1)]:
            x=fixture()
            x[field]=value
            with self.assertRaises(ValueError):analyze(x)

if __name__=="__main__":unittest.main()
