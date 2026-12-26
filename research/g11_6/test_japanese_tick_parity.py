"""Deterministic causal Renko tick event tests."""
import unittest
import pandas as pd
from research.g11_6.japanese_tick_parity import tick_renko,compare

class TickRenkoTests(unittest.TestCase):
    def test_two_brick_reversal_timestamp(self):
        index=pd.date_range("2024-03-05",periods=7,freq="1min",tz="UTC")
        prices=pd.Series([100,101,102,101,100,99,98],index=index,dtype=float)
        turns=tick_renko(prices,1.)
        self.assertEqual(len(turns),1)
        self.assertEqual(turns[0]["signal"],-1)
        self.assertEqual(turns[0]["time"],index[4].isoformat())
    def test_append_only_prefix_invariance(self):
        index=pd.date_range("2024-03-05",periods=20,freq="1min",tz="UTC")
        prices=pd.Series([100,101,102,101,100,99,98,99,100,101]*2,index=index,dtype=float)
        for n in (7,10,15):
            self.assertEqual(tick_renko(prices.iloc[:n],1.),
                             [e for e in tick_renko(prices,1.) if pd.Timestamp(e["time"])<=index[n-1]])
    def test_reject_zero_brick(self):
        with self.assertRaises(ValueError):tick_renko(pd.Series([100.,101.]),0.)
    def test_no_events_not_parity_proof(self):
        t=pd.DataFrame({"bid":[100.,100.,100.],"ask":[100.5]*3},
            index=pd.date_range("2024-03-05",periods=3,freq="1min",tz="UTC"))
        self.assertFalse(compare(t)["parity_confirmed"])
if __name__=="__main__":unittest.main()
