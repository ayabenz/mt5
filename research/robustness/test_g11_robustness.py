import unittest
import numpy as np
import pandas as pd
from g11_robustness import block_bootstrap,delayed_signals

class RobustnessTests(unittest.TestCase):
    def test_bootstrap_reproducible(self):
        a=block_bootstrap([-1,2,-1,2,2])
        self.assertEqual(a,block_bootstrap([-1,2,-1,2,2]))
        self.assertTrue(a["insufficient_sample"])
    def test_all_losses(self):
        a=block_bootstrap([-1.]*20)
        self.assertEqual(a["probability_negative_return"],1.)
        self.assertEqual(a["probability_closed_drawdown_ge_10pct"],1.)
    def test_all_wins(self):
        a=block_bootstrap([1.]*300)
        self.assertEqual(a["probability_negative_return"],0.)
        self.assertEqual(a["closed_drawdown_p95"],0.)
        self.assertFalse(a["insufficient_sample"])
    def test_empty_and_invalid(self):
        self.assertEqual(block_bootstrap([])["runs"],0)
        with self.assertRaises(ValueError):block_bootstrap([np.nan])
    def test_delay_drops_missing_quote(self):
        idx=pd.date_range("2024-01-01",periods=5,freq="min",tz="UTC")
        frame=pd.DataFrame(index=idx.delete(3))
        s=pd.DataFrame({"signal":[1,0,1]},index=idx[:3])
        out=delayed_signals(frame,s)
        self.assertEqual(list(out.index),[idx[1]])
        self.assertEqual(out.signal.tolist(),[1])

if __name__=="__main__":unittest.main()
