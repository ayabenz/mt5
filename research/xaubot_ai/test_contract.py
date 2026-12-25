import importlib.util
import unittest
from pathlib import Path
p=Path(__file__).resolve().parent/"experiment.py"
spec=importlib.util.spec_from_file_location("experiment",p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Contract(unittest.TestCase):
 def test_bad_timestamp_order(self):
  with self.assertRaisesRegex(ValueError,"Non-monotonic"):
   m.verify(m.synthetic().reverse())
 def test_missing_bar(self):
  df=m.synthetic()
  with self.assertRaisesRegex(ValueError,"irregular"):
   m.verify(df.slice(0,300).vstack(df.slice(301)))
 def test_feature_whitelist(self):
  for x in ("target","target_return","future_close","swing_high"):
   self.assertNotIn(x,m.FEATURES)
 def test_no_mt5_execution_interface(self):
  s=p.read_text()
  for x in ("import MetaTrader5","order_send(","trade.Buy(","trade.Sell("):
   self.assertNotIn(x,s)
if __name__=="__main__":unittest.main()
