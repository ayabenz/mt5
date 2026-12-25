"""Research-only causal signal regression with synthetic bid/ask M1 data.

Extending the future must never change an earlier completed-bar decision.
"""
import unittest
import numpy as np
import pandas as pd
from strategy_lab import strategy_signals

BASE={"entry":"trend_retest","rsi_floor_buy":52,"rsi_ceiling_buy":70,
      "rsi_floor_sell":30,"rsi_ceiling_sell":48,
      "min_body":0.0,"min_relative_volume":0.0,"min_trend_atr":0.0}

def synthetic():
    n=9600
    t=pd.date_range("2024-01-01",periods=n,freq="min",tz="UTC")
    z=np.arange(n)
    mid=2000+z*.002 + np.sin(z/34.)*1.2 + np.sin(z/140.)*.4
    op=mid
    close=mid+.08*np.sin(z*.27)
    hi=np.maximum(op,close)+.12
    lo=np.minimum(op,close)-.12
    ask=.15
    return pd.DataFrame({"bid_open":op,"bid_high":hi,"bid_low":lo,"bid_close":close,
        "ask_open":op+ask,"ask_high":hi+ask,"ask_low":lo+ask,"ask_close":close+ask,
        "bid_volume":np.full(n,5.0),"ask_volume":np.full(n,4.0)},index=t)

class CausalSignalTests(unittest.TestCase):
    def test_future_extension_cannot_change_completed_signals(self):
        frame=synthetic()
        prefix=frame.iloc[:6000]
        for entry in ("trend_retest","channel_breakout_12",
                      "liquidity_sweep_reversal","volatility_squeeze_breakout"):
            c=dict(BASE,entry=entry)
            short=strategy_signals(prefix,c)
            long=strategy_signals(frame,c)
            common=short.index.intersection(long.index)
            self.assertGreater(len(common),100)
            pd.testing.assert_frame_equal(
                short.loc[common[-100:],["signal","atr14"]],
                long.loc[common[-100:],["signal","atr14"]],
                check_exact=False,rtol=1e-12,atol=1e-12)
    def test_future_spike_does_not_repaint_past(self):
        frame=synthetic()
        modified=frame.copy()
        modified.loc[modified.index[6000:],"bid_high"]+=100
        modified.loc[modified.index[6000:],"ask_high"]+=100
        c=dict(BASE,entry="liquidity_sweep_reversal")
        first=strategy_signals(frame,c)
        changed=strategy_signals(modified,c)
        before=first.index[first.index<=frame.index[6000]]
        pd.testing.assert_series_equal(first.loc[before,"signal"],changed.loc[before,"signal"])

if __name__=="__main__":
    unittest.main()
