import unittest

import pandas as pd

from temporal_ema import WINDOWS,delayed_cross_conjunction

class TemporalEMATests(unittest.TestCase):
    def sample(self):
        idx=pd.to_datetime([
            "2024-01-01T00:05:00Z","2024-01-01T00:10:00Z",
            "2024-01-01T00:15:00Z","2024-01-01T00:20:00Z",
            "2024-01-01T01:00:00Z","2024-01-01T01:05:00Z"])
        dv=pd.DataFrame({"signal":[0,1,1,1,1,1],"segment":[0]*6,
            "atr14":[1.]*6},index=idx)
        ema=dv.copy()
        ema["signal"]=[1,0,0,0,0,0]
        return dv,ema
    def test_current_cross_and_previous_complete_bars(self):
        dv,ema=self.sample()
        self.assertEqual(delayed_cross_conjunction(dv,ema,1).signal.sum(),0)
        self.assertEqual(delayed_cross_conjunction(dv,ema,2).signal.tolist(),
                         [0,1,0,0,0,0])
        self.assertEqual(delayed_cross_conjunction(dv,ema,3).signal.tolist(),
                         [0,1,1,0,0,0])
        self.assertEqual(delayed_cross_conjunction(dv,ema,6).signal.tolist(),
                         [0,1,1,1,0,0])
    def test_no_future_leakage(self):
        dv,ema=self.sample()
        for window in WINDOWS:
            full=delayed_cross_conjunction(dv,ema,window)
            small=delayed_cross_conjunction(dv.iloc[:4],ema.iloc[:4],window)
            self.assertEqual(full.signal.iloc[:4].tolist(),small.signal.tolist())
    def test_segment_reset(self):
        dv,ema=self.sample()
        dv.loc[dv.index[1]:,"segment"]=1
        ema["segment"]=dv["segment"]
        self.assertEqual(delayed_cross_conjunction(dv,ema,12).signal.sum(),0)
    def test_mismatched_frame_rejected(self):
        dv,ema=self.sample()
        with self.assertRaises(ValueError):
            delayed_cross_conjunction(dv,ema.iloc[1:],3)
        with self.assertRaises(ValueError):
            delayed_cross_conjunction(dv,ema,10)

if __name__=="__main__":unittest.main()
