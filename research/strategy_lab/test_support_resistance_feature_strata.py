"""Contracts for causal breakout feature stratification and denominators."""
import unittest
import pandas as pd
import numpy as np
from support_resistance_feature_strata import features,analyze,summarize,wilson,bin_of

def mframe():
    ts=pd.date_range("2024-02-01 08:00",periods=125,freq="5min",tz="UTC")
    m=pd.DataFrame({
        "decision":ts,"segment":[0]*len(ts),
        "atr14":[1.]*len(ts),"hatr":[4.]*len(ts),
        "bid_close":[102.]*len(ts),
        "hrtouches":[3.]*len(ts),"hrreaction":[1.5]*len(ts),
        "hstouches":[2.]*len(ts),"hsreaction":[.8]*len(ts),
    })
    return m

def event(timestamp):
    return {"breakout_time":timestamp.isoformat(),
            "side":"BUY_above_resistance","zone_level":100.,
            "zone_half_width":1.,"momentum_confirmed":False,
            "retest_confirmed":False,"retest_time":None}

class FeatureStrataContracts(unittest.TestCase):
    def test_frozen_prior_atr_and_breakout_distance(self):
        m=mframe()
        e=event(m.decision.iloc[120])
        before=features(m,[e])[0]
        self.assertEqual(before["zone_touches"],"3-4")
        self.assertEqual(before["zone_reaction"],"1-2 H1ATR")
        self.assertEqual(before["relative_volatility"],"0.8-1.2 prior")
        self.assertEqual(before["breakout_distance"],"1+ ATR")
        self.assertEqual(before["utc_period"],"13-20 UTC")
        m.loc[121:,"atr14"]=1000.
        m.loc[121:,"hrtouches"]=99.
        self.assertEqual(features(m,[e])[0],before)
    def test_unavailable_causal_atr_history(self):
        m=mframe()
        self.assertEqual(features(m,[event(m.decision.iloc[10])])[0]
            ["relative_volatility"],"unavailable")
    def test_wilson_interval(self):
        lo,hi=wilson(50,100)
        self.assertTrue(39<lo<41)
        self.assertTrue(59<hi<61)
        self.assertIsNone(wilson(0,0))
    def test_equal_boundary_is_next_bin(self):
        self.assertEqual(bin_of(.25,(.25,.5),("low","middle","high")),"middle")
    def test_excluded_windows_not_failures(self):
        m=mframe()
        e=event(m.decision.iloc[120])
        idx=pd.date_range(e["breakout_time"],periods=30,freq="min")
        market=pd.DataFrame({"bid_high":[102.1]*30,"bid_low":[101.9]*30},index=idx)
        out=analyze(market,m,[e])
        metric=summarize(out)["all"]["all"]["60"]["1.5/1"]
        self.assertEqual(metric["complete"],0)
        self.assertEqual(metric["excluded_incomplete"],1)
        self.assertIsNone(metric["favorable_pct_decisive"])
    def test_all_classified_when_complete(self):
        m=mframe()
        e=event(m.decision.iloc[120])
        idx=pd.date_range(e["breakout_time"],periods=130,freq="min")
        market=pd.DataFrame({"bid_high":[102.1]*130,"bid_low":[101.9]*130},index=idx)
        out=analyze(market,m,[e])
        metric=summarize(out)["all"]["all"]["60"]["1.5/1"]
        self.assertEqual(metric["complete"],1)
        self.assertEqual(metric["neither"],1)
        self.assertEqual(metric["favorable_first"]+metric["adverse_first"]+
            metric["ambiguous_same_m1"]+metric["neither"],1)

if __name__=="__main__":
    unittest.main()
