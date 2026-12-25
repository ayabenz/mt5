"""End-to-end, non-repainting execution tests for AI-declared strategies."""
import copy
import unittest
import pandas as pd
from open_strategy import compile_program,validate_program
from test_open_strategy import GOOD
from test_signal_causality import synthetic

def invented():
    p=copy.deepcopy(GOOD)
    p["indicators"].append({
        "id":"innovation","kind":"formula","frame":"M5","period":30,"source":"close",
        "formula":{"op":"div","left":{
           "op":"sub","left":{"ref":"close"},"right":{"ref":"fast"}},
           "right":{"op":"rolling_std","arg":{"ref":"close"},"window":30}}})
    p["buy_rule"]={"op":"and","args":[p["buy_rule"],
         {"op":"gt","left":{"ref":"innovation"},"right":{"value":0.0}}]}
    return p

class OpenExecution(unittest.TestCase):
 def test_dynamic_indicators_and_higher_timeframe_compile(self):
    frame=synthetic()
    out=compile_program(frame,invented())
    self.assertGreater(len(out),100)
    self.assertEqual(set(["signal","atr14","segment"]),set(out.columns))
    self.assertTrue(set(out.signal.unique()).issubset({-1,0,1}))
 def test_prefix_stability_no_future_leakage(self):
    frame=synthetic()
    first=compile_program(frame.iloc[:6400],invented())
    full=compile_program(frame,invented())
    common=first.index.intersection(full.index)
    pd.testing.assert_frame_equal(
        first.loc[common[-200:],["signal","atr14"]],
        full.loc[common[-200:],["signal","atr14"]],
        check_exact=False,rtol=1e-12,atol=1e-12)
 def test_reject_model_python_and_custom_web_code(self):
    p=invented()
    p["indicators"][-1]["formula"]={"op":"import","url":"https://example.com/model.py"}
    with self.assertRaises(ValueError):validate_program(p)

if __name__=="__main__":unittest.main()
