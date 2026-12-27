"""Synthetic exit-policy and SR variant regression checks."""
import unittest
import pandas as pd
import numpy as np
from backtest_v3 import simulate
from support_resistance_v2 import make_signals,NAMES

def bar_frame(data):
    ix=pd.date_range("2024-01-02 08:00",periods=len(data),freq="min",tz="UTC")
    rows=[]
    for px,hi,lo in data:
        rows.append({"bid_open":px,"bid_high":hi,"bid_low":lo,"bid_close":px,
                     "ask_open":px+.30,"ask_high":hi+.30,"ask_low":lo+.30,
                     "ask_close":px+.30,"bid_volume":1.,"ask_volume":1.})
    return pd.DataFrame(rows,index=ix)

class SRVariantContracts(unittest.TestCase):
    def test_custom_zone_stop_is_used(self):
        frame=bar_frame([(100,100.1,99.7),(100,100.1,98.5)])
        entry=pd.DataFrame({"signal":[1],"atr14":[1.],"segment":[0],
                            "sr_sl_price":[99.],"sr_tp_price":[103.]},index=[frame.index[0]])
        result=simulate(frame,entry,0,0,risk=.01,include_trades=True,daily_dd_limit=.03)
        self.assertEqual(result["trades"],1)
        self.assertEqual(result["trade_ledger"][0]["reason"],"stop")
        self.assertEqual(result["risk_per_trade_pct"],1.)
    def test_zone_stop_reprices_fixed_rr_target(self):
        # Entry at 100.30, zone SL=99.00 -> 1.30 risk and 1.95 reward.
        # The old bug used an ATR-based TP at 102.55 independently
        # of the actual stop. A valid 1.5R TP should be 102.25.
        frame=bar_frame([(100,100.1,99.9),(100,102.3,99.9)])
        entry=pd.DataFrame({"signal":[1],"atr14":[1.],"segment":[0],
                            "sr_sl_price":[99.]},index=[frame.index[0]])
        result=simulate(frame,entry,0,0,risk=.01,include_trades=True,
                        daily_dd_limit=.03)
        self.assertEqual(result["rejected"]["invalid_signal"],0)
        self.assertEqual(result["trades"],1)
        self.assertEqual(result["trade_ledger"][0]["reason"],"take")
        self.assertAlmostEqual(result["trade_ledger"][0]["realized_r_multiple"],1.5,places=4)
    def test_zone_stop_invalid_if_target_exceeds_guard(self):
        frame=bar_frame([(100,100.1,99.9)])
        entry=pd.DataFrame({"signal":[1],"atr14":[1.],"segment":[0],
                            "sr_sl_price":[95.]},index=[frame.index[0]])
        result=simulate(frame,entry,0,0,risk=.01,daily_dd_limit=.03)
        self.assertEqual(result["rejected"]["invalid_signal"],1)

    def test_bad_zone_target_rejected(self):
        frame=bar_frame([(100,100.1,99.9)])
        entry=pd.DataFrame({"signal":[1],"atr14":[1.],"segment":[0],
                            "sr_sl_price":[99.],"sr_tp_price":[101.]},index=[frame.index[0]])
        result=simulate(frame,entry,0,0,risk=.01,daily_dd_limit=.03)
        self.assertEqual(result["trades"],0)
        self.assertEqual(result["rejected"]["invalid_signal"],1)
    def test_no_change_to_default_exit_policy(self):
        frame=bar_frame([(100,100.1,99.9)])
        entry=pd.DataFrame({"signal":[1],"atr14":[1.],"segment":[0]},index=[frame.index[0]])
        self.assertEqual(simulate(frame,entry,0,0,risk=.01)["eligible_signals"],1)
    def test_daily_dd_parameter_is_bounded(self):
        frame=bar_frame([(100,100.1,99.9)])
        e=pd.DataFrame({"signal":[0],"atr14":[1.],"segment":[0]},index=[frame.index[0]])
        for v in (-.1,0,.06):
            with self.assertRaises(ValueError):
                simulate(frame,e,0,0,daily_dd_limit=v)
    def test_variant_names_are_all_present(self):
        self.assertEqual(set(NAMES),{f"SR-{i:02d}" for i in range(5,14)})

if __name__=="__main__":
    unittest.main()
