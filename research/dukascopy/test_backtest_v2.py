#!/usr/bin/env python3
"""Regression tests for the gap-safe Dukascopy research proxy."""
import importlib.util
from pathlib import Path
import unittest
import pandas as pd

spec = importlib.util.spec_from_file_location("backtest_v2", Path(__file__).with_name("backtest_v2.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def sample(start="2024-01-02", n=400):
    idx = pd.date_range(start, periods=n, freq="min", tz="UTC")
    close = [2000 + i*.001 for i in range(n)]
    return pd.DataFrame({
        "bid_open": close, "bid_high": [x+.1 for x in close],
        "bid_low": [x-.1 for x in close], "bid_close": close,
        "ask_open": [x+.3 for x in close], "ask_high": [x+.4 for x in close],
        "ask_low": [x+.2 for x in close], "ask_close": [x+.3 for x in close],
        "bid_volume": [1.]*n, "ask_volume": [1.]*n}, index=idx)


class ResearchContract(unittest.TestCase):
    def test_closed_complete_m5_only(self):
        df=sample(n=12).drop(sample(n=12).index[4])
        bars=mod.closed_bars(df,"5min",5)
        self.assertEqual(len(bars),1)
        self.assertEqual(bars.index[0],pd.Timestamp("2024-01-02 00:05",tz="UTC"))

    def test_gap_resets_ema(self):
        a=sample(n=320)
        b=sample(start="2024-01-09",n=320)
        df=pd.concat([a,b])
        m5=mod.indicator_bars(mod.closed_bars(df,"5min",5))
        first_second=m5.loc[m5.index>=pd.Timestamp("2024-01-09",tz="UTC")].iloc[0]
        self.assertTrue(pd.isna(first_second.ema50))

    def test_no_future_m15_h1(self):
        df=sample(n=600)
        signal=mod.signals(df)
        self.assertTrue((signal.index.minute % 5 == 0).all())
        self.assertTrue(set(signal.signal.unique()).issubset({-1,0,1}))

    def test_min_lot_over_risk_rejected(self):
        df=sample(start="2024-01-02 08:00",n=3)
        event=pd.DataFrame({"signal":[1],"atr14":[100_000.],"segment":[0]},
                           index=[df.index[0]])
        out=mod.simulate(df,event,0.,0.)
        self.assertEqual(out["trades"],0)
        self.assertEqual(out["rejected"]["minlot"],1)
        self.assertFalse(out["open_position_at_end"])


if __name__=="__main__":
    unittest.main()
