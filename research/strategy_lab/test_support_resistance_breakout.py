"""Synthetic anti-lookahead contracts for the breakout research strategy."""
import unittest
import pandas as pd
import numpy as np
from support_resistance_breakout import breakout_signals, VARIANTS

def sample():
    n=12
    close=[99,99.4,101.2,100.9,102.1,102.5,102,101.8,101.6,101.7,101.8,101.9]
    opens=[99,99,99.5,100.4,101.5,102,102.1,102,101.9,101.6,101.7,101.8]
    high=[100,100.1,101.4,101.2,102.4,102.7,102.4,102.1,101.9,101.9,102,102.1]
    low=[98,98.5,99.3,99.9,101.3,101.7,101.5,101.1,101,101.2,101.4,101.7]
    ix=pd.date_range("2024-01-02 08:00",periods=n,freq="5min",tz="UTC")
    m=pd.DataFrame({
        "decision":ix+pd.Timedelta(minutes=5),
        "segment":np.zeros(n,dtype=int),
        "bid_close":close,"bid_open":opens,"bid_high":high,"bid_low":low,
        "bid_volume":[10]*n,"ask_volume":[10]*n,
        "atr14":[2.]*n,"hatr":[2.]*n,"htrend":[1]*n,"ftrend":[1]*n,
        "hrlevel":[100.]*n,"hslevel":[95.]*n,
    })
    return m

class CausalBreakoutTests(unittest.TestCase):
    def test_all_expected_variants_created(self):
        self.assertEqual(set(breakout_signals(sample())),set(VARIANTS))
    def test_closed_candle_breakout_then_later_retest(self):
        output=breakout_signals(sample())
        self.assertEqual(int(output["BR-01"].signal.iloc[2]),1)
        self.assertEqual(int(output["BR-02"].signal.iloc[2]),0)
        self.assertEqual(int(output["BR-02"].signal.iloc[3]),1)
    def test_wick_only_is_not_breakout(self):
        m=sample()
        m.loc[2,"bid_close"]=100.1
        out=breakout_signals(m)
        self.assertEqual(int(out["BR-01"].signal.iloc[2]),0)
    def test_no_future_candle_dependency(self):
        m=sample()
        original=breakout_signals(m)
        m.loc[5:,"bid_close"]=500
        m.loc[5:,"bid_high"]=501
        changed=breakout_signals(m)
        for name in VARIANTS:
            self.assertEqual(original[name].signal.iloc[:5].tolist(),
                             changed[name].signal.iloc[:5].tolist())
    def test_no_signal_crossing_market_segment(self):
        m=sample()
        m.loc[2:,"segment"]=1
        out=breakout_signals(m)
        self.assertEqual(int(out["BR-01"].signal.iloc[2]),0)
    def test_momentum_requires_volume_and_body(self):
        m=sample()
        m.loc[2,"bid_volume"]=100
        m.loc[2,"ask_volume"]=100
        m.loc[2,"bid_open"]=99.3
        m.loc[2,"bid_low"]=99.3
        # Only 1 preceding bar here: min_periods=20 prevents a premature trigger.
        out=breakout_signals(m)
        self.assertEqual(int(out["BR-03"].signal.iloc[2]),0)

if __name__=="__main__":
    unittest.main()
