import unittest
from trade_audit import summarize_trades,audit

def trade(pnl,entry="2024-03-01",reason="stop"):
    return {"pnl_idr":pnl,"entry":entry,"reason":reason}

class LedgerAuditTests(unittest.TestCase):
    def test_pnl_and_losing_streak(self):
        r=summarize_trades([trade(-10),trade(-20),trade(30),trade(-5)])
        self.assertEqual(r["net_pnl_idr"],-5)
        self.assertEqual(r["longest_consecutive_loss"],2)
        self.assertEqual(r["exit_reasons"]["stop"],4)
        self.assertFalse(r["strategy_approved"])
    def test_no_trades_fails_open_no_promotion(self):
        r=summarize_trades([])
        self.assertEqual(r["status"],"no_trades")
        self.assertFalse(r["strategy_approved"])
    def test_holdout_guard(self):
        with self.assertRaises(ValueError):
            audit({"holdout_untouched":False,"training_only_no_validation_evaluated":True,
                   "arms":{"baseline":{"trades":1,"trade_ledger":[trade(1)]}}})
    def test_count_guard(self):
        with self.assertRaises(ValueError):
            audit({"holdout_untouched":True,"training_only_no_validation_evaluated":True,
                   "arms":{"baseline":{"trades":2,"trade_ledger":[trade(1)]}}})
    def test_nonfinite_rejected(self):
        with self.assertRaises(ValueError):
            summarize_trades([trade(float("nan"))])
    def test_invalid_period_rejected(self):
        with self.assertRaises(ValueError):
            summarize_trades([trade(5,entry="2026-03-01")])
