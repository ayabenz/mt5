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
  gapped=df.slice(0,300).vstack(df.slice(301))
  m.verify(gapped)
  ids=m.segments(gapped)
  self.assertEqual(ids[299],0)
  self.assertEqual(ids[300],1)
 def test_gap_causal_indicator_prefix(self):
  from datetime import timedelta
  import polars as pl
  upstream=Path("_vendor/xaubot-ai")
  if not (upstream/"src/feature_eng.py").exists():self.skipTest("Pinned upstream absent")
  df=m.synthetic()
  times=df["time"].to_list()
  for idx in range(280,len(times)):
   times[idx]=times[idx]+timedelta(minutes=10)
  df=df.with_columns(pl.Series("time",times))
  full=m.causal_check(df,upstream)
  prefix=m.engineer(df.head(321),upstream)
  self.assertAlmostEqual(full["rsi"][320],prefix["rsi"][-1],places=8)
 def test_misaligned_bar_rejected(self):
  from datetime import timedelta
  df=m.synthetic()
  times=df["time"].to_list()
  times[300]=times[300]+timedelta(seconds=1)
  with self.assertRaisesRegex(ValueError,"misaligned"):
   m.verify(df.with_columns(__import__("polars").Series("time",times)))
 def test_feature_whitelist(self):
  for x in ("target","target_return","future_close","swing_high"):
   self.assertNotIn(x,m.FEATURES)
 def test_no_mt5_execution_interface(self):
  s=p.read_text()
  for x in ("import MetaTrader5","order_send(","trade.Buy(","trade.Sell("):
   self.assertNotIn(x,s)
if __name__=="__main__":unittest.main()
