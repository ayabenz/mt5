"""Causal regression for independently reviewed structural indicator primitives."""
import unittest
import numpy as np
import pandas as pd
from open_strategy import _series,validate_program,compile_program
from structural_research import reviewed_programs
from strategy_lab import candidate_id
from test_signal_causality import synthetic

def candles():
    n=32
    idx=pd.date_range("2024-01-01",periods=n,freq="5min",tz="UTC")
    values=pd.DataFrame({"bid_open":100.,"bid_high":101.,"bid_low":99.,
                         "bid_close":100.,"bid_volume":10.,"atr14":1.,
                         "segment":0},index=idx)
    # bullish gap exists at t=10: low[t] > high[t-2].
    values.loc[idx[10],["bid_open","bid_high","bid_low","bid_close"]]=[103.2,104.,103.,103.6]
    # retest must wait until next candle: lower wick touches prior gap.
    values.loc[idx[11],["bid_open","bid_high","bid_low","bid_close"]]=[102.7,104.,102.,103.6]
    # bearish gap at t=20, retested at t=21.
    values.loc[idx[20],["bid_open","bid_high","bid_low","bid_close"]]=[96.8,97.,96.,96.2]
    values.loc[idx[21],["bid_open","bid_high","bid_low","bid_close"]]=[98.3,98.8,96.7,97.2]
    return values

def spec(kind,period=6):
    return {"id":"concept","kind":kind,"frame":"M5","period":period,"source":"close"}

class CausalStructureTests(unittest.TestCase):
    def test_bull_gap_is_detected_only_on_subsequent_retest(self):
        f=candles()
        v=_series(f,spec("fvg_bull_retest"))
        self.assertEqual(v.iloc[10],0.)
        self.assertEqual(v.iloc[11],1.)
        self.assertEqual(v.iloc[:10].sum(),0.)
    def test_bear_gap_only_after_three_candle_detection(self):
        f=candles()
        v=_series(f,spec("fvg_bear_retest"))
        self.assertEqual(v.iloc[20],0.)
        self.assertEqual(v.iloc[21],1.)
    def test_sweep_and_structure_break_use_previous_levels(self):
        f=candles()
        bull=_series(f,spec("sweep_bull_reversal",4))
        bear=_series(f,spec("sweep_bear_reversal",4))
        up=_series(f,spec("structure_break_up",4))
        self.assertIn(1.,set(bull.unique())|set(bear.unique())|set(up.unique()))
    def test_segment_reset_prevents_cross_session_gap(self):
        f=candles()
        f.loc[f.index[11]:,"segment"]=1
        v=_series(f,spec("fvg_bull_retest"))
        self.assertEqual(v.iloc[11],0.)
    def test_indicator_prefix_stability(self):
        frame=candles()
        for kind in ("fvg_bull_retest","fvg_bear_retest",
                     "sweep_bull_reversal","sweep_bear_reversal",
                     "structure_break_up","structure_break_down",
                     "choppiness","efficiency_ratio"):
            with self.subTest(kind=kind):
                first=_series(frame.iloc[:26],spec(kind))
                whole=_series(frame,spec(kind))
                pd.testing.assert_series_equal(first,whole.iloc[:26])
    def test_new_fallbacks_compile_without_repainting(self):
        frame=synthetic()
        new=list(reviewed_programs())[-4:]
        self.assertTrue(any(any(i["kind"]=="fvg_bull_retest" for i in p["indicators"]) for p in new))
        for p in new:
            with self.subTest(candidate=candidate_id(p)):
                before=compile_program(frame.iloc[:6400],p)
                after=compile_program(frame,p)
                common=before.index.intersection(after.index)
                pd.testing.assert_frame_equal(before.loc[common[-100:],["signal","atr14"]],
                    after.loc[common[-100:],["signal","atr14"]],
                    check_exact=False,rtol=1e-12,atol=1e-12)
    def test_reject_unreviewed_indicators_and_future_offsets(self):
        import copy
        p=copy.deepcopy(list(reviewed_programs())[-4])
        p["indicators"][0]["kind"]="python_eval"
        with self.assertRaises(ValueError):validate_program(p)
        p=copy.deepcopy(list(reviewed_programs())[-4])
        p["indicators"][0]["period"]=-1
        with self.assertRaises(ValueError):validate_program(p)

if __name__=="__main__":
    unittest.main()
