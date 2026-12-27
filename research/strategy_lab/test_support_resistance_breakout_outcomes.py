"""Regression tests for M1 event-based breakout outcome analysis."""
import unittest
import pandas as pd
from support_resistance_breakout_outcomes import future_observation,summarize,analyze

def sample(n=121):
    index=pd.date_range("2024-01-02 08:00",periods=n,freq="min",tz="UTC")
    rows=[dict(bid_open=100.,bid_high=100.1,bid_low=99.9,bid_close=100.) for _ in index]
    return pd.DataFrame(rows,index=index)

class OutcomeContracts(unittest.TestCase):
    def test_first_bar_of_clock_is_future_not_signal_candle(self):
        df=sample()
        df.loc[df.index[0],"bid_high"]=103.
        result=future_observation(df,df.index[1],100.,1.,1,99.,.25,15)
        self.assertFalse(result["targets"]["2.0"]["favorable_reached"])
    def test_future_favorable_and_adverse_first_passage(self):
        df=sample()
        df.loc[df.index[1],"bid_high"]=101.2
        df.loc[df.index[3],"bid_low"]=98.8
        result=future_observation(df,df.index[0],100.,1.,1,99.,.25,15)
        self.assertEqual(result["targets"]["1.0"]["first_passage"],"favorable_first")
        self.assertEqual(result["targets"]["1.0"]["minutes_to_favorable"],2)
        self.assertTrue(result["targets"]["1.0"]["adverse_reached"])
    def test_same_m1_is_ambiguous(self):
        df=sample()
        df.loc[df.index[1],"bid_high"]=101.1
        df.loc[df.index[1],"bid_low"]=98.9
        r=future_observation(df,df.index[0],100.,1.,1,99.,.25,15)
        self.assertEqual(r["targets"]["1.0"]["first_passage"],"ambiguous_same_m1")
    def test_sell_mfe_mae_direction_correct(self):
        df=sample()
        df.loc[df.index[2],"bid_low"]=98.0
        df.loc[df.index[3],"bid_high"]=101.1
        r=future_observation(df,df.index[0],100.,1.,-1,101.,.25,15)
        self.assertEqual(r["mfe_atr"],2.)
        self.assertEqual(r["mae_atr"],1.1)
    def test_truncated_horizon_is_excluded(self):
        df=sample(15)
        self.assertIsNone(future_observation(df,df.index[1],100.,1.,1,99.,.25,15))
    def test_missing_minute_is_excluded(self):
        df=sample(25).drop(sample(25).index[4])
        self.assertIsNone(future_observation(df,df.index[0],100.,1.,1,99.,.25,15))
    def test_retest_clock_begins_after_confirmation(self):
        df=sample()
        ix=pd.date_range("2024-01-02 08:00",periods=3,freq="5min",tz="UTC")
        m=pd.DataFrame({"decision":ix,"bid_close":[100.,100.,100.],
           "atr14":[1.,1.,1.]})
        event={"breakout_time":ix[0].isoformat(),"retest_time":ix[1].isoformat(),
            "retest_confirmed":True,"side":"BUY_above_resistance",
            "zone_level":99.,"zone_half_width":.25,"momentum_confirmed":False}
        df.loc[df.index[1],"bid_high"]=104.
        out=analyze(df,m,[event])[0]
        self.assertTrue(out["observations"]["breakout"]["15"]["targets"]["2.0"]["favorable_reached"])
        self.assertFalse(out["observations"]["retest"]["15"]["targets"]["2.0"]["favorable_reached"])
    def test_summary_uses_valid_denominator(self):
        df=sample(20)
        obs=future_observation(df,df.index[0],100.,1.,1,99.,.25,15)
        events=[
            {"side":"BUY_above_resistance","momentum_confirmed":False,
             "retest_confirmed":False,"breakout_time":"2024-01-02T08:00:00+00:00",
             "observations":{"breakout":{"15":obs}}},
            {"side":"SELL_below_support","momentum_confirmed":False,
             "retest_confirmed":False,"breakout_time":"2024-01-02T08:05:00+00:00",
             "observations":{"breakout":{"15":None}}}]
        r=summarize(events)
        self.assertEqual(r["all"]["clocks"]["breakout"]["15"]["eligible"],1)
        self.assertEqual(r["all"]["clocks"]["breakout"]["15"]["excluded_incomplete"],1)
if __name__=="__main__":
    unittest.main()
