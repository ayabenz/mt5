import importlib.util
import unittest
from pathlib import Path
import numpy as np
import polars as pl

root=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("xaubot_smc_walk_forward",root/"walk_forward.py")
wf=importlib.util.module_from_spec(spec)
spec.loader.exec_module(wf)

class CausalSMC(unittest.TestCase):
 def test_prefix_invariance_no_future_pivot(self):
  df=wf.base.synthetic()
  full=wf.structure(df)
  for i in (100,320,480):
   prefix=wf.structure(df.head(i+1))
   np.testing.assert_allclose(full[i],prefix[-1],equal_nan=True,rtol=0,atol=0)
 def test_gap_resets_smc_history(self):
  df=wf.base.synthetic()
  times=df["time"].to_list()
  from datetime import timedelta
  for i in range(300,len(times)):
   times[i]+=timedelta(minutes=20)
  df=df.with_columns(pl.Series("time",times))
  x=wf.structure(df)
  self.assertTrue(np.isnan(x[300:312]).all())
  self.assertTrue(np.isfinite(x[312]).all())
 def test_bos_uses_previous_candles_only(self):
  df=wf.base.synthetic()
  full=wf.structure(df)
  i=320
  prev=np.max(df["high"].to_numpy()[i-12:i])
  self.assertEqual(full[i,0],float(df["close"][i]>prev))
 def test_ablation_never_sends_orders(self):
  src=(root/"walk_forward.py").read_text()
  for text in ("order_send(","trade.Buy(","trade.Sell(","MetaTrader5"):
   self.assertNotIn(text,src)
if __name__=="__main__":unittest.main()
