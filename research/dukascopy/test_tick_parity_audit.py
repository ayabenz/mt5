#!/usr/bin/env python3
"""Synthetic first-touch and Bid/Ask CSV validation tests."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
import pandas as pd

spec=importlib.util.spec_from_file_location("tick_parity_audit",Path(__file__).with_name("tick_parity_audit.py"))
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def synthetic_ticks():
    t=pd.to_datetime(["2024-03-05T10:00:00Z","2024-03-05T10:00:05Z",
                      "2024-03-05T10:00:10Z","2024-03-05T10:00:20Z"])
    return pd.DataFrame({"bidPrice":[100,101.2,98.8,100],
                         "askPrice":[100.3,101.5,99.1,100.3]},
                         index=t)


class TickAuditContracts(unittest.TestCase):
    def test_tick_first_take_when_ohlc_both_hit(self):
        ticks=synthetic_ticks()
        ts=ticks.index[0]
        self.assertEqual(mod.first_touch(ticks,ts,1,99.,101.),"take")

    def test_sell_first_stop_when_ohlc_both_hit(self):
        ticks=synthetic_ticks()
        ts=ticks.index[0]
        self.assertEqual(mod.first_touch(ticks,ts,-1,101.,99.5),"stop")

    def test_crossed_quote_rejected(self):
        ticks=synthetic_ticks()
        with tempfile.TemporaryDirectory() as d:
            csv=Path(d)/"raw.csv"
            bad=pd.DataFrame({"timestamp":(ticks.index.astype("int64")//1_000_000),
                "bidPrice":[100,100,100,100],
                "askPrice":[100.1,100.1,99.9,100.1]})
            bad.to_csv(csv,index=False)
            with self.assertRaises(ValueError):
                mod.normalize_ticks(csv,pd.Timestamp("2024-03-05",tz="UTC"),
                                    pd.Timestamp("2024-03-06",tz="UTC"))

    def test_missing_tick_minute_not_fabricated(self):
        t=synthetic_ticks()
        out=mod.reconstructed_ohlc(t)
        self.assertEqual(len(out.loc[out[("bidPrice","count")]>0]),1)

    def test_tick_order_changes_outcome_not_candle_range(self):
        a=synthetic_ticks()
        b=a.copy()
        b.iloc[1],b.iloc[2]=a.iloc[2].copy(),a.iloc[1].copy()
        ts=a.index[0]
        self.assertEqual(mod.first_touch(a,ts,1,99.,101.),"take")
        self.assertEqual(mod.first_touch(b,ts,1,99.,101.),"stop")


if __name__=="__main__":
    unittest.main()
