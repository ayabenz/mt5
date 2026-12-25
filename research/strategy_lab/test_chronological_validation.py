"""Independent validation isolation: no holdout candles and no strategy mutation."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import pandas as pd
from strategy_validation import validate_period,verify_frozen,VAL_START,VAL_END,RISK
from strategy_lab import validate,candidate_id

C={"entry":"volatility_squeeze_breakout","rsi_floor_buy":52,"rsi_ceiling_buy":70,
   "rsi_floor_sell":30,"rsi_ceiling_sell":48,
   "min_body":0.0,"min_relative_volume":0.0,"min_trend_atr":0.0}

class ChronologicalValidationTests(unittest.TestCase):
    def test_validates_only_frozen_candidate_and_pre_holdout_candles(self):
        c=validate(C)
        src={"candidate":c,"candidate_id":candidate_id(c),
             "training_only":True,"strategy_approved":False,"risk_policy":RISK,
             "training_start":"2023-01-01","training_end_exclusive":"2025-05-01",
             "candidate_result":{"profit_factor":1.6,"trades":350,
               "net_closed_pnl_idr":10000,"max_equity_drawdown_estimate":.07,
               "halted_by_total_dd":False}}
        self.assertEqual(verify_frozen(src),c)
        rows=pd.DatetimeIndex(["2025-01-01T01:00:00Z",
                               "2025-05-02T00:00:00Z",
                               "2026-01-28T00:00:00Z",
                               "2026-02-10T00:00:00Z"])
        frame=pd.DataFrame({"bid_close":[1.0,1.1,1.2,1.3]},index=rows)
        def signals_only(data, candidate):
            self.assertEqual(candidate,c)
            self.assertTrue((data.index<VAL_END).all())
            return pd.DataFrame({"signal":1,"atr14":1.0},index=data.index)
        def simulated(bars,decisions,commission,slippage,include_trades=False,exit_policy=None):
            self.assertTrue((bars.index>=VAL_START).all())
            self.assertTrue((bars.index<VAL_END).all())
            self.assertTrue((decisions.index<VAL_END).all())
            self.assertEqual((commission,slippage,include_trades,exit_policy),(3.5,.05,True,None))
            return {"trades":1,"profit_factor":1.2,"net_closed_pnl_idr":100,
                    "max_equity_drawdown_estimate":.01,"halted_by_total_dd":False,
                    "trade_ledger":[{"pnl_idr":100,"realized_r_multiple":1,
                      "direction":1,"entry_hour_utc":9,"reason":"take",
                      "exit_on_entry_bar":False}],"rejected":{},"risk_events":[]}
        with tempfile.TemporaryDirectory() as temp:
            paths=[Path(temp)/"2025.parquet",Path(temp)/"2026.parquet"]
            for p in paths:p.write_bytes(b"synthetic-fixture")
            with patch("strategy_validation.strategy_signals",side_effect=signals_only),\
                 patch("strategy_validation.simulate",side_effect=simulated):
                report=validate_period(frame,c,paths)
        self.assertTrue(report["validation_only"])
        self.assertFalse(report["holdout_evaluated"])
        self.assertFalse(report["used_for_parameter_selection"])
        self.assertFalse(report["strategy_approved"])
        self.assertEqual(report["diagnosis"]["trade_count"],1)

if __name__=="__main__":
    unittest.main()
