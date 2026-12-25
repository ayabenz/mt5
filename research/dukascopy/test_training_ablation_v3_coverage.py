#!/usr/bin/env python3
"""Frozen V3 coverage metadata must never alter execution or data split."""
import unittest
import pandas as pd
from training_ablation_v3 import year_counts, first_total_drawdown_stop

class TrainingCoverageTests(unittest.TestCase):
    def test_source_and_causal_signal_counts_by_year(self):
        idx=pd.DatetimeIndex(["2023-06-01T08:00:00Z","2024-06-01T08:00:00Z","2025-04-30T08:00:00Z"])
        frame=pd.DataFrame({"signal":[1,0,-1]},index=idx)
        self.assertEqual(year_counts(frame),{"2023":1,"2024":1,"2025":1})
        self.assertEqual(year_counts(frame,signal_only=True),{"2023":1,"2024":0,"2025":1})
    def test_total_dd_halt_event_only(self):
        result={"halted_by_total_dd":True,"risk_events":[
            {"time":"2023-02-01","type":"daily_3pct"},
            {"time":"2023-02-02","type":"max_10pct"}]}
        self.assertEqual(first_total_drawdown_stop(result),"2023-02-02")
        self.assertIsNone(first_total_drawdown_stop({"risk_events":[]}))

if __name__=="__main__":
    unittest.main()
