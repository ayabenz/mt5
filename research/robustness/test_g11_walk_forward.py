import unittest
from unittest.mock import patch

import pandas as pd
from g11_walk_forward import select_candidate,evaluate,FOLDS,MIN_TRAIN_TRADES,reject_reasons

class WalkForwardTests(unittest.TestCase):
    def result(self,pf=1.5,trades=100,dd=.03,halt=False):
        return {"profit_factor":pf,"trades":trades,
                "max_equity_drawdown_estimate":dd,
                "halted_by_total_dd":halt,
                "net_closed_pnl_idr":1200.}
    def test_abstain_with_insufficient_training(self):
        self.assertIsNone(select_candidate({"a":self.result(trades=19)}))
        self.assertIsNone(select_candidate({"a":self.result(pf=.9)}))
        self.assertIsNone(select_candidate({"a":self.result(halt=True)}))
    def test_rejection_audit_all_reasons(self):
        r=self.result(pf=.8,trades=12,dd=.11,halt=True)
        self.assertEqual(set(reject_reasons(r)),{
            "insufficient_training_trades",
            "profit_factor_not_above_one",
            "drawdown_halt",
            "drawdown_not_below_10pct"})
        self.assertEqual(reject_reasons(self.result()),[])
        self.assertIsNone(select_candidate({"x":r}))
    def test_select_without_future_data(self):
        rows={"a":self.result(pf=1.4,trades=80),"b":self.result(pf=1.6,trades=100)}
        self.assertEqual(select_candidate(rows),"b")
        self.assertEqual(select_candidate({"x":self.result(trades=MIN_TRAIN_TRADES)}),"x")
    def test_fold_dates_no_overlap_and_train_only(self):
        for i,(start,train_end,test_end) in enumerate(FOLDS):
            self.assertLess(start,train_end)
            self.assertLess(train_end,test_end)
            self.assertLessEqual(test_end,"2025-05-01")
            if i:self.assertEqual(train_end,FOLDS[i-1][2])
    def test_selector_does_not_access_next_fold(self):
        idx=pd.date_range("2023-01-01","2025-04-30",freq="D",tz="UTC")
        frame=pd.DataFrame({"irrelevant":range(len(idx))},index=idx)
        decision=pd.DataFrame({"signal":0},index=idx)
        candidates={"a":{"exit":{"sl_atr":2,"reward_risk":2.5}}}
        observed=[]
        def mock_sim(f,s,commission,slippage,**kwargs):
            observed.append((f.index.min(),f.index.max(),
                             kwargs.get("diagnostic_only",False)))
            return self.result(pf=.8,trades=10)
        with patch("g11_walk_forward.strategy_signals",return_value=decision),patch(
            "g11_walk_forward.simulate",side_effect=mock_sim):
            report=evaluate(frame,candidates)
        self.assertEqual(report["abstained_folds"],4)
        self.assertEqual(report["evaluated_folds"],0)
        self.assertEqual(len(observed),4)
        for (_,last,is_shadow),(_,end,_) in zip(observed,FOLDS):
            self.assertLess(last,pd.Timestamp(end,tz="UTC"))
            self.assertTrue(is_shadow)
        self.assertFalse(report["independent_oos_evaluated"])
        self.assertFalse(report["strategy_approved"])
        for fold in report["folds"]:
            self.assertIn("insufficient_training_trades",fold["training_rejection_reasons"]["a"])

if __name__=="__main__":
    unittest.main()
