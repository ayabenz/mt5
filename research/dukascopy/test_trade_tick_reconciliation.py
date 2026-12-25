#!/usr/bin/env python3
"""Deterministic simulated-trade tick replay regression tests (synthetic quotes)."""
import importlib.util
from pathlib import Path
import unittest
import pandas as pd

spec=importlib.util.spec_from_file_location("trade_tick_reconciliation",Path(__file__).with_name("trade_tick_reconciliation.py"))
rec=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rec)


def fixture():
    start=pd.Timestamp("2024-03-05 10:00:00",tz="UTC")
    idx=pd.DatetimeIndex([start,start+pd.Timedelta(seconds=10),start+pd.Timedelta(seconds=20)])
    ticks=pd.DataFrame({"bidPrice":[100,103.0,97.5],
                        "askPrice":[100.3,103.3,97.8]},index=idx)
    source=pd.DataFrame({"bid_open":[100.],"ask_open":[100.3]},index=[start])
    decisions=pd.DataFrame({"signal":[1],"atr14":[1.]},index=[start])
    trade={"entry":start.isoformat(),"exit":start.isoformat(),"direction":1,
           "lot":.01,"reason":"stop","pnl_idr":-28000}
    return trade,ticks,source,decisions


class TickReplayContracts(unittest.TestCase):
    def test_same_bar_take_can_disagree_with_v3_stop_first(self):
        trade,ticks,source,signals=fixture()
        result=rec.replay_one(trade,ticks,source,signals)
        self.assertEqual(result["tick_reason"],"take")
        self.assertFalse(result["reason_matches_v3"])
        self.assertEqual(result["entry_quote_difference"],0)

    def test_uses_last_known_m5_signal_at_entry(self):
        trade,ticks,source,signals=fixture()
        signals.loc[signals.index[0],"signal"]=-1
        with self.assertRaisesRegex(ValueError,"does not match source signal"):
            rec.replay_one(trade,ticks,source,signals)

    def test_no_touch_is_censored_not_falsely_profitable(self):
        trade,ticks,source,signals=fixture()
        ticks.loc[:,"bidPrice"]=[100,100.1,100.2]
        ticks.loc[:,"askPrice"]=[100.3,100.4,100.5]
        result=rec.replay_one(trade,ticks,source,signals)
        self.assertTrue(result["censored"])
        self.assertNotIn("tick_quote_pnl_idr",result)

    def test_validation_trade_rejected(self):
        trade,ticks,source,signals=fixture()
        trade["entry"]="2025-07-01T10:00:00+00:00"
        trade["exit"]=trade["entry"]
        with self.assertRaises(ValueError):
            rec.replay_one(trade,ticks,source,signals)


if __name__=="__main__":
    unittest.main()
