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
    def test_risk_halt_is_recorded_not_misreported_as_missing_bars(self):
        a=audit({"holdout_untouched":True,"training_only_no_validation_evaluated":True,
            "arms":{"baseline":{"trades":1,"trade_ledger":[trade(-5,entry="2023-04-01")],
                    "halted_by_total_dd":True,
                    "risk_events":[{"time":"2023-04-02T00:00:00+00:00","type":"max_10pct"}]}}})
        self.assertTrue(a["arms"]["baseline"]["halted_by_total_dd"])
        self.assertEqual(a["arms"]["baseline"]["observed_max_dd_event_utc"],"2023-04-02T00:00:00+00:00")
        self.assertIn("cannot establish signal or data absence",a["risk_halt_limitation"])
        self.assertFalse(a["strategy_approved"])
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
