import unittest
from trade_diagnosis import analyze,check_diagnosis
def trade(pnl,direction=1,hour=9,reason="stop",r=None):
    return {"pnl_idr":pnl,"realized_r_multiple":pnl/100 if r is None else r,
            "direction":direction,"entry_hour_utc":hour,"reason":reason,
            "exit_on_entry_bar":True}
class DiagnosisTests(unittest.TestCase):
    def test_empty_is_explicitly_insufficient(self):
        d=analyze({"trade_ledger":[],"trades":0,"rejected":{"spread":2},
                   "risk_events":[],"halted_by_total_dd":False})
        self.assertEqual(d["primary_observation"],"no_executed_trades")
        self.assertIsNone(d["realized_r"]["mean"])
    def test_loss_path_and_no_leakage(self):
        x=[trade(-100),trade(-100),trade(150,-1,10,"take")]
        d=analyze({"trade_ledger":x,"trades":3,"rejected":{"spread":2},
                   "risk_events":[{"type":"max_10pct"}],"halted_by_total_dd":True})
        self.assertEqual(d["longest_consecutive_loss_count"],2)
        self.assertEqual(d["exit_reasons"],{"stop":2,"take":1})
        self.assertEqual(d["by_direction"]["sell"]["trades"],1)
        self.assertEqual(d["primary_observation"],"total_drawdown_halt")
        self.assertNotIn("trade_ledger",d)
        self.assertEqual(check_diagnosis({"diagnosis":d,"candidate_result":{"trades":3}}),d)
    def test_session_and_atr_partitions_are_descriptive(self):
        data={"trades":3,"trade_ledger":[
            dict(trade(-100),entry_atr14=1.0,entry_hour_utc=2),
            dict(trade(100,reason="take"),entry_atr14=2.0,entry_hour_utc=10),
            dict(trade(-100),entry_atr14=3.0,entry_hour_utc=18)],
            "risk_events":[]}
        d=analyze(data)
        self.assertTrue(d["atr_buckets_not_for_selection"])
        self.assertEqual(d["by_fixed_utc_session"]["asia_00_07"]["trades"],1)
        self.assertEqual(d["by_fixed_utc_session"]["europe_08_15"]["trades"],1)
        self.assertEqual(d["by_fixed_utc_session"]["us_16_23"]["trades"],1)
        self.assertEqual(sum(x["trades"] for x in d["by_descriptive_atr_tercile"].values()),3)

    def test_mismatched_ledger_fails(self):
        with self.assertRaises(ValueError):analyze({"trades":2,"trade_ledger":[trade(-100)]})
if __name__=="__main__":
    unittest.main()
