#!/usr/bin/env python3
"""Training ablation tests, including explicit anti-lookahead assertions."""
import importlib.util
from pathlib import Path
import unittest
import pandas as pd
import numpy as np

spec=importlib.util.spec_from_file_location("training_ablation",Path(__file__).with_name("training_ablation.py"))
ab=importlib.util.module_from_spec(spec)
# backtest_v2 is on sys.path when unittest discover uses -s research/dukascopy
spec.loader.exec_module(ab)


def mock_m1(minutes=300):
    idx=pd.date_range("2024-02-05T00:00:00Z",periods=minutes,freq="min")
    base=2000+np.arange(minutes)*.001
    return pd.DataFrame({
       "bid_open":base,"bid_high":base+.3,"bid_low":base-.3,
       "bid_close":base+.05,"ask_open":base+.2,"ask_high":base+.5,
       "ask_low":base-.1,"ask_close":base+.25,
       "bid_volume":np.full(minutes,1.),"ask_volume":np.full(minutes,1.)
    },index=idx)


class CausalAblationTests(unittest.TestCase):
    def test_relative_volume_is_past_only(self):
        first=mock_m1()
        base=ab.enrich_causal_features(first)
        edited=first.copy()
        edited.loc[edited.index[250]:,"bid_volume"]=99.
        later=ab.enrich_causal_features(edited)
        cutoff=pd.Timestamp("2024-02-05T04:10:00Z")
        pd.testing.assert_frame_equal(base.loc[base.index < cutoff],
                                      later.loc[later.index < cutoff])

    def test_volume_includes_only_complete_m5(self):
        frame=mock_m1().drop(pd.Timestamp("2024-02-05T04:14:00Z"))
        f=ab.enrich_causal_features(frame)
        self.assertNotIn(pd.Timestamp("2024-02-05T04:15:00Z"),f.index)

    def test_filters_do_not_introduce_signals(self):
        data=pd.DataFrame({"signal":[1,-1,0,1],
                           "rel_volume":[1.,1.4,1.8,float("nan")],
                           "body_strength":[.7,.3,.9,.9]})
        for _,k in ab.FROZEN_FILTERS:
            result=ab.filtered_signals(data,k)
            self.assertTrue(((result.signal==0)|(result.signal==data.signal)).all())
        both=ab.filtered_signals(data,"both")
        self.assertEqual(list(both.signal),[0,0,0,0])


if __name__=="__main__":
    unittest.main()
