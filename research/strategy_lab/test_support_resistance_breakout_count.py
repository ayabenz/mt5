"""Regression tests for counting distinct breakout events, not trading signals."""
import unittest
import pandas as pd
import numpy as np
from support_resistance_breakout_count import count_events,summarize

def example():
    closes=[99,99.4,101.2,101.1,101.3,100.2,101.4,101.8,99.5,100.3]
    opens =[99,99.0,99.5,100.9,101.0,100.8,100.4,101.2,100.3,99.7]
    lows  =[98,98.5,99.3,99.9,100.1,99.9,100.0,100.8,99.0,99.2]
    highs =[100,100.1,101.4,101.3,101.5,101.2,101.6,102,101.0,101.3]
    n=len(closes)
    ix=pd.date_range("2024-01-02 08:00",periods=n,freq="5min",tz="UTC")
    return pd.DataFrame({
        "decision":ix+pd.Timedelta(minutes=5),"segment":[0]*n,
        "bid_close":closes,"bid_open":opens,"bid_high":highs,"bid_low":lows,
        "bid_volume":[10]*n,"ask_volume":[10]*n,
        "atr14":[2.]*n,"hatr":[2.]*n,"htrend":[1]*n,"ftrend":[1]*n,
        "hrlevel":[100.]*n,"hslevel":[95.]*n})

class BreakoutCountContracts(unittest.TestCase):
    def test_breakout_and_first_retest_count_once(self):
        data=example()
        events=count_events(data)
        buy=[e for e in events if e["side"].startswith("BUY")]
        self.assertEqual(len(buy),1)
        self.assertTrue(buy[0]["retest_confirmed"])
        self.assertEqual(buy[0]["retest_time"],data.decision.iloc[3].isoformat())
    def test_no_premature_confirmation(self):
        m=example().iloc[:3].copy()
        events=count_events(m)
        self.assertEqual(len(events),1)
        self.assertFalse(events[0]["retest_confirmed"])
    def test_no_future_leakage_for_breakout_event(self):
        m=example()
        before=count_events(m.iloc[:3].copy())
        m.loc[3:,"bid_close"]=300
        after=count_events(m)
        self.assertEqual(before[0]["breakout_time"],after[0]["breakout_time"])
        self.assertEqual(before[0]["zone_level"],after[0]["zone_level"])
    def test_counts(self):
        events=[{"breakout_time":"2023-01-01T00:00:00+00:00",
             "side":"BUY_above_resistance","momentum_confirmed":True,
             "retest_confirmed":False}]
        r=summarize(events)
        self.assertEqual(r["all"]["breakout_events"],1)
        self.assertEqual(r["all"]["retest_confirmed"],0)
        self.assertEqual(r["2024"]["breakout_events"],0)

if __name__=="__main__":
    unittest.main()
