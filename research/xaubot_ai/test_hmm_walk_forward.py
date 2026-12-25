import importlib.util
import unittest
from pathlib import Path
from types import SimpleNamespace
from datetime import timedelta
import numpy as np
import polars as pl

ROOT=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location("xaubot_hmm_research",ROOT/"hmm_walk_forward.py")
h=importlib.util.module_from_spec(sp)
sp.loader.exec_module(h)

class Identity:
 def transform(self,x):return np.asarray(x,dtype=float)

class FilterTests(unittest.TestCase):
 def fixed_model(self):
  return SimpleNamespace(
   startprob_=np.array([0.5,0.5]),
   transmat_=np.array([[0.9,0.1],[0.1,0.9]]),
   means_=np.array([[0.0,0.0],[2.0,1.0]]),
   covars_=np.stack([np.eye(2),np.eye(2)]))
 def test_forward_prefix_invariance(self):
  z=np.array([[.1,.3],[1.9,.8],[-.1,.2],[1.5,.7],[0,0]],dtype=float)
  ids=np.zeros(5,dtype=int)
  full=h.forward_filter(z,ids,self.fixed_model(),Identity())
  for end in range(1,len(z)+1):
   prefix=h.forward_filter(z[:end],ids[:end],self.fixed_model(),Identity())
   np.testing.assert_allclose(prefix,full[:end],rtol=1e-12,atol=1e-12)
 def test_gap_forgets_previous_state(self):
  model=self.fixed_model()
  z=np.array([[2,1],[2,1],[.1,.3],[2,1],[.1,.3]],dtype=float)
  ids=np.array([0,0,1,1,1])
  full=h.forward_filter(z,ids,model,Identity())
  fresh=h.forward_filter(z[2:],ids[2:],model,Identity())
  np.testing.assert_allclose(full[2:],fresh,atol=1e-12)
 def test_nan_emission_resets_filter(self):
  z=np.array([[2,1],[np.nan,np.nan],[.1,.3]],dtype=float)
  out=h.forward_filter(z,np.array([0,0,0]),self.fixed_model(),Identity())
  self.assertTrue(np.isnan(out[1]).all())
  single=h.forward_filter(z[2:],np.array([0]),self.fixed_model(),Identity())
  np.testing.assert_allclose(out[2],single[0])
 def test_emissions_respect_close_gaps(self):
  df=h.base.synthetic()
  times=df["time"].to_list()
  for i in range(300,len(times)):times[i]+=timedelta(minutes=20)
  df=df.with_columns(pl.Series("time",times))
  z,seg=h.observations(df)
  self.assertEqual(seg[300],1)
  self.assertTrue(np.isnan(z[300]).all())
  self.assertTrue(np.isfinite(z[301]).all())
 def test_input_no_order_functions(self):
  src=(ROOT/"hmm_walk_forward.py").read_text()
  for token in ("order_send(","trade.Buy(","trade.Sell(","import MetaTrader5"):
   self.assertNotIn(token,src)
if __name__=="__main__":unittest.main()
