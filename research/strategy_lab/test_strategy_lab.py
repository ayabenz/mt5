import unittest
from strategy_lab import validate,candidate_id,strategy_signals

BASE={"entry":"trend_pullback","rsi_floor_buy":52,"rsi_ceiling_buy":70,
      "rsi_floor_sell":30,"rsi_ceiling_sell":48,
      "min_body":0.0,"min_relative_volume":0.0,"min_trend_atr":0.0}

class StrategyLabTests(unittest.TestCase):
    def test_valid_modes_and_stable_identity(self):
        x=dict(BASE)
        self.assertEqual(validate(x)["entry"],"trend_pullback")
        x["entry"]="trend_breakout"
        self.assertNotEqual(candidate_id(x),candidate_id(BASE))
    def test_structural_generation_modes(self):
        x=dict(BASE)
        for entry in ("trend_retest","channel_breakout_6","channel_breakout_12","trend_impulse","volatility_squeeze_breakout","liquidity_sweep_reversal"):
            x["entry"]=entry
            self.assertEqual(validate(x)["entry"],entry)

    def test_rejects_execution_and_risk_modification(self):
        for key,value in (("risk",.05),("daily_drawdown_limit",.20),
                          ("max_total_dd",.30),("code","exec('danger')"),
                          ("source","2026")):
            x=dict(BASE,keyvalue=0)
            x.pop("keyvalue")
            x[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                validate(x)
    def test_rejects_unbounded_parameters(self):
        for key,value in (("rsi_floor_buy",25),("min_body",-.5),
                          ("min_relative_volume",8),("min_trend_atr",3)):
            x=dict(BASE);x[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                validate(x)
    def test_schema_no_arbitrary_python(self):
        x=dict(BASE);x["entry"]="lambda frame: frame"
        with self.assertRaises(ValueError):validate(x)

if __name__=="__main__":unittest.main()
