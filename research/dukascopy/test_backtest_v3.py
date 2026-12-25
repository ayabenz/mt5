#!/usr/bin/env python3
"""V3 synthetic price-path regression contract; all test prices are illustrative."""
import importlib.util
from pathlib import Path
import unittest
import pandas as pd

spec=importlib.util.spec_from_file_location("backtest_v3",Path(__file__).with_name("backtest_v3.py"))
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def bars(items, start="2024-01-02 08:00:00"):
    dates=pd.date_range(start,periods=len(items),freq="min",tz="UTC")
    records=[]
    for bid,hi,lo,close in items:
        records.append(dict(bid_open=bid,bid_high=hi,bid_low=lo,bid_close=close,
                            ask_open=bid+.30,ask_high=hi+.30,
                            ask_low=lo+.30,ask_close=close+.30,
                            bid_volume=1.,ask_volume=1.))
    return pd.DataFrame(records,index=dates)


def event(idx,side=1,atr=1.):
    return pd.DataFrame({"signal":[side],"atr14":[atr],"segment":[0]},index=[idx])


class EntryMinuteExecution(unittest.TestCase):
    def test_buy_sl_in_entry_minute(self):
        # Entry ask=100.30, SL=98.80; low=98 => stop inside entry M1.
        df=bars([(100,101,98,100)])
        r=m.simulate(df,event(df.index[0]),0,0,include_trades=True)
        self.assertEqual(r["trades"],1)
        self.assertEqual(r["entry_bar_stops"],1)
        self.assertTrue(r["trade_ledger"][0]["exit_on_entry_bar"])
        self.assertLess(r["net_closed_pnl_idr"],0)
        self.assertLess(r["trade_ledger"][0]["realized_r_multiple"],0)
        self.assertGreater(r["trade_ledger"][0]["entry_atr14"],0)

    def test_sell_sl_in_entry_minute_uses_ask(self):
        # Sell at 100 bid, SL=101.5, ask high=102.30 => stop.
        df=bars([(100,102,99,100)])
        r=m.simulate(df,event(df.index[0],side=-1),0,0,include_trades=True)
        self.assertEqual(r["entry_bar_stops"],1)
        self.assertLess(r["net_closed_pnl_idr"],0)

    def test_simultaneous_stop_and_take_assumes_stop(self):
        df=bars([(100,104,98,101)])
        r=m.simulate(df,event(df.index[0]),0,0,include_trades=True)
        self.assertEqual(r["trade_ledger"][0]["reason"],"stop")

    def test_no_new_entry_on_exit_minute(self):
        df=bars([(100,100.5,99.9,100),(100.2,100.6,98,99)])
        events=pd.DataFrame({"signal":[1,1],"atr14":[1.,1.],"segment":[0,0]},index=df.index)
        r=m.simulate(df,events,0,0,include_trades=True)
        self.assertEqual(r["trades"],1)
        self.assertEqual(r["entry_bar_stops"],0)

    def test_gap_stop_fills_at_worse_open(self):
        df=bars([(100,100.5,99.9,100),(98,98.1,97,97.5)])
        r=m.simulate(df,event(df.index[0]),0,0,include_trades=True)
        self.assertEqual(r["gap_stops"],1)
        self.assertLess(r["net_closed_pnl_idr"],-30000)

    def test_shadow_full_period_keeps_trading_after_total_dd(self):
        # Initial sharp stop violates 10% under production 2% sizing,
        # but 0.1% shadow risk must keep evaluating later entries.
        df=bars([(100,100.5,99.8,100),
                 (60,60.5,59.8,60),
                 (100,100.5,98.0,99),
                 (100,100.5,98.0,99)])
        ev=pd.DataFrame({"signal":[1,1,1,1],
                         "atr14":[1.,1.,1.,1.],
                         "segment":[0,0,0,0]},index=df.index)
        production=m.simulate(df,ev,0,0)
        shadow=m.simulate(df,ev,0,0,risk=.001,
                          diagnostic_only=True,include_trades=True)
        self.assertTrue(production["halted_by_total_dd"])
        self.assertFalse(shadow["halted_by_total_dd"])
        self.assertTrue(shadow["evaluated_to_end_of_input"])
        self.assertTrue(shadow["shadow_fractional_lots"])
        self.assertFalse(shadow["valid_for_ea_promotion"])
        self.assertGreater(shadow["trades"],production["trades"])
        self.assertLess(shadow["trade_ledger"][0]["lot"],.01)

    def test_shadow_is_never_default_or_promotable(self):
        df=bars([(100,101,98,100)])
        base=m.simulate(df,event(df.index[0]),0,0)
        self.assertFalse(base["diagnostic_only"])
        self.assertTrue(base["drawdown_limits_enforced"])
        self.assertEqual(base["risk_per_trade_pct"],2.0)
        with self.assertRaises(ValueError):
            m.simulate(df,event(df.index[0]),0,0,risk=.02,
                       diagnostic_only=True)
        with self.assertRaises(ValueError):
            m.simulate(df,event(df.index[0]),0,0,risk=.001,
                       diagnostic_only="yes")

    def test_bounded_strategy_exit_policy(self):
        df=bars([(100,101,98,100)])
        signal=event(df.index[0])
        m.simulate(df,signal,0,0,exit_policy={"sl_atr":2.0,"reward_risk":2.5})
        with self.assertRaises(ValueError):
            m.simulate(df,signal,0,0,exit_policy={"sl_atr":50,"reward_risk":1})
        with self.assertRaises(ValueError):
            m.simulate(df,signal,0,0,exit_policy={"sl_atr":1.5,"reward_risk":1,"risk":.99})

    def test_user_authorized_risk_policy(self):
        df=bars([(100,101.0,98.0,100)])
        event_frame=event(df.index[0])
        result=m.simulate(df,event_frame,0,0)
        self.assertEqual(result["trades"],1)
        with self.assertRaises(ValueError):
            m.simulate(df,event_frame,0,0,risk=.021)

    def test_minimum_lot_remains_risk_bounded(self):
        df=bars([(100,100.2,99.8,100)])
        r=m.simulate(df,event(df.index[0],atr=100000),0,0)
        self.assertEqual(r["rejected"]["minlot"],1)
        self.assertEqual(r["trades"],0)

    def test_cannot_resume_after_max_dd(self):
        df=bars([(100,100.5,99.9,100),(70,70.5,69,70),(100,100.5,99.8,100)])
        events=pd.DataFrame({"signal":[1,1,1],"atr14":[1.,1.,1.],"segment":[0,0,0]},index=df.index)
        r=m.simulate(df,events,0,0)
        self.assertEqual(r["trades"],1)
        self.assertTrue(r["halted_by_total_dd"])


if __name__=="__main__":
    unittest.main()
