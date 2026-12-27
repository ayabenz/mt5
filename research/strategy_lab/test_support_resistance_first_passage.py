"""Synthetic causality and exclusive first-passage outcome tests."""
import unittest
import numpy as np
import pandas as pd
from support_resistance_first_passage import (
    window_distances,first_passage,analyze,summarize,HORIZONS,FAVORABLE,ADVERSE)

def market(n=150):
    idx=pd.date_range("2024-02-01 08:00",periods=n,freq="min",tz="UTC")
    return pd.DataFrame({"bid_open":100.,"bid_high":100.1,"bid_low":99.9,"bid_close":100.},index=idx)

class FirstPassageContracts(unittest.TestCase):
    def test_all_16_combinations_and_four_horizons(self):
        self.assertEqual(len(FAVORABLE)*len(ADVERSE),16)
        self.assertEqual(HORIZONS,(15,30,60,120))
    def test_directional_order(self):
        f=np.array([0,.1,1.6,2.1])
        a=np.array([0,.2,.4,1.3])
        result=first_passage(f,a,1.5,1.)
        self.assertEqual(result["outcome"],"favorable_first")
        self.assertEqual(result["minutes_to_first_favorable"],3)
        self.assertEqual(first_passage(f,a,2.,1.)["outcome"],"ambiguous_same_m1")
        self.assertEqual(first_passage(f,a,2.,.3)["outcome"],"adverse_first")
        self.assertEqual(first_passage(f,a,3.,2.)["outcome"],"neither")
    def test_same_bar_hits_are_ambiguous(self):
        f=np.array([.1,1.6])
        a=np.array([.1,1.3])
        self.assertEqual(first_passage(f,a,1.5,1.)["outcome"],"ambiguous_same_m1")
    def test_signal_candle_not_in_future_window(self):
        df=market()
        df.loc[df.index[0],"bid_high"]=105.
        f,a=window_distances(df,df.index[1],100.,1.,1,15)
        self.assertLess(max(f),.5)
    def test_sell_inverse(self):
        df=market()
        df.loc[df.index[2],"bid_low"]=98.
        df.loc[df.index[3],"bid_high"]=101.
        f,a=window_distances(df,df.index[0],100.,1.,-1,15)
        self.assertEqual(max(f),2.)
        self.assertEqual(max(a),1.)
        self.assertEqual(first_passage(f,a,1.5,.5)["outcome"],"favorable_first")
    def test_missing_minute_is_not_failure(self):
        df=market().drop(market().index[5])
        self.assertIsNone(window_distances(df,df.index[0],100.,1.,1,15))
    def test_truncated_window_is_not_failure(self):
        df=market(15)
        self.assertIsNone(window_distances(df,df.index[1],100.,1.,1,15))
    def test_retest_clock_only_after_retest_close(self):
        df=market()
        df.loc[df.index[1],"bid_high"]=103.
        decision=pd.DataFrame({"decision":[df.index[0],df.index[5]],
            "bid_close":[100.,100.],"atr14":[1.,1.]})
        e={"breakout_time":df.index[0].isoformat(),"retest_time":df.index[5].isoformat(),
           "retest_confirmed":True,"momentum_confirmed":False,
           "side":"BUY_above_resistance"}
        out=analyze(df,decision,[e])[0]
        self.assertEqual(out["results"]["breakout"]["15"]["2/1"]["outcome"],"favorable_first")
        self.assertEqual(out["results"]["retest"]["15"]["2/1"]["outcome"],"neither")
        a=summarize([out])["all"]["origins"]["retest"]["15"]
        self.assertEqual(a["eligible"],1)
        self.assertEqual(a["pairs"]["2/1"]["favorable_first"],0)
    def test_summary_denominator_censored(self):
        df=market(30)
        decision=pd.DataFrame({"decision":[df.index[0],df.index[20]],
            "bid_close":[100.,100.],"atr14":[1.,1.]})
        e=[{"breakout_time":df.index[0].isoformat(),"retest_time":None,
            "retest_confirmed":False,"momentum_confirmed":False,
            "side":"BUY_above_resistance"},
           {"breakout_time":df.index[20].isoformat(),"retest_time":None,
            "retest_confirmed":False,"momentum_confirmed":False,
            "side":"SELL_below_support"}]
        rows=analyze(df,decision,e)
        item=summarize(rows)["all"]["origins"]["breakout"]["15"]
        self.assertEqual(item["eligible"],1)
        self.assertEqual(item["excluded_incomplete"],1)
        self.assertEqual(item["pairs"]["1.5/1"]["neither"],1)

if __name__=="__main__":
    unittest.main()
