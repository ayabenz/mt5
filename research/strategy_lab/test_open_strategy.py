import unittest
from open_strategy import validate_program,compile_program,calculate_formula
GOOD={"entry":"expression_v1",
 "indicators":[
  {"id":"fast","kind":"ema","frame":"M5","period":12,"source":"close"},
  {"id":"slow","kind":"ema","frame":"H1","period":36,"source":"close"}],
 "buy_rule":{"op":"and","args":[
  {"op":"gt","left":{"ref":"close"},"right":{"ref":"fast"}},
  {"op":"gt","left":{"ref":"close"},"right":{"ref":"slow"}}]},
 "sell_rule":{"op":"lt","left":{"ref":"close"},"right":{"ref":"fast"}},
 "exit":{"sl_atr":1.5,"reward_risk":2.0}}
class OpenStrategies(unittest.TestCase):
 def test_accepts_new_indicator_and_two_timeframes(self):
  self.assertEqual(validate_program(GOOD)["exit"]["reward_risk"],2.0)
 def test_rejects_remote_code_and_future_leak(self):
  for key in ("code","python","github_url","risk","shift_negative"):
   c=dict(GOOD,**{key:"import os"})
   with self.assertRaises(ValueError):validate_program(c)
 def test_rejects_long_or_tainted_lookback(self):
  import copy
  c=copy.deepcopy(GOOD);c["indicators"][0]["period"]=-1
  with self.assertRaises(ValueError):validate_program(c)
  c=copy.deepcopy(GOOD);c["indicators"][0]["period"]=5000
  with self.assertRaises(ValueError):validate_program(c)
 def test_original_composite_indicator_allowed(self):
  import copy
  p=copy.deepcopy(GOOD)
  p["indicators"].append({"id":"invented","kind":"formula","frame":"M5","period":20,
    "source":"close","formula":{"op":"div",
        "left":{"op":"sub","left":{"ref":"close"},"right":{"ref":"fast"}},
        "right":{"op":"rolling_std","arg":{"ref":"close"},"window":30}}})
  self.assertEqual(validate_program(p)["indicators"][-1]["kind"],"formula")
 def test_formula_rejects_future_and_arbitrary_code(self):
  import copy
  p=copy.deepcopy(GOOD)
  p["indicators"].append({"id":"unsafe","kind":"formula","frame":"M5","period":14,
    "source":"close","formula":{"op":"lag","arg":{"ref":"close"},"bars":-1}})
  with self.assertRaises(ValueError):validate_program(p)
  p["indicators"][-1]["formula"]={"op":"python","expr":"exec('bad')"}
  with self.assertRaises(ValueError):validate_program(p)
 def test_rejects_unbounded_exit(self):
  import copy
  c=copy.deepcopy(GOOD);c["exit"]["sl_atr"]=12.0
  with self.assertRaises(ValueError):validate_program(c)
 def test_rejects_unknown_expression(self):
  import copy
  c=copy.deepcopy(GOOD);c["buy_rule"]={"op":"exec","args":[]}
  with self.assertRaises(ValueError):validate_program(c)
if __name__=="__main__":unittest.main()
