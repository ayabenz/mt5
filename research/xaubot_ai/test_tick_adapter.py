import csv,gzip,hashlib,importlib.util,tempfile,unittest
from pathlib import Path

module=Path(__file__).resolve().parent/"ticks_to_m5.py"
spec=importlib.util.spec_from_file_location("xaubot_ticks",module)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class TickAdapterTests(unittest.TestCase):
 def test_normalized_bid_ticks(self):
  with tempfile.TemporaryDirectory() as tmp:
   base=Path(tmp);source=base/"month.csv.gz"
   with gzip.open(source,"wt",newline="") as f:
    w=csv.writer(f);w.writerow(["utc_timestamp_msc","bid","ask","source_volume"])
    w.writerows([[1704067200000,2050,2050.5,1],['2024.01.01 00:00:10.000',2051,2051.5,1],
                 [1704067500000,2049,2049.5,1],[1704067500000,2052,2052.5,1], [1704067800000,2051,2051.5,1]])
   out=base/"m5.csv";report=base/"manifest.json"
   r=m.convert(source,out,report,hashlib.sha256(source.read_bytes()).hexdigest())
   self.assertEqual(r["source_ticks"],5)
   self.assertEqual(r["closed_m5_bid_bars"],2)
   self.assertEqual(r["observed_gaps"],0)
   self.assertEqual(r["orders_sent"],0)
   rows=list(csv.DictReader(out.open()))
   self.assertEqual(rows[0]["time"],"2024-01-01 00:05:00")
   self.assertEqual(rows[0]["open"],"2050.00000")
   self.assertEqual(rows[0]["high"],"2051.00000")
   self.assertEqual(rows[1]["close"],"2052.00000")
   with self.assertRaisesRegex(ValueError,"SHA256 mismatch"):
    m.convert(source,out,report,"0"*64)
 def test_timestamp_regression_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/"bad.csv.gz"
   with gzip.open(p,"wt",newline="") as f:
    w=csv.writer(f);w.writerow(["utc_timestamp_msc","bid","ask","source_volume"])
    w.writerows([[1704067500000,2050,2051,1],[1704067200000,2050,2051,1]])
   with self.assertRaisesRegex(ValueError,"Unsorted"):
    m.convert(p,Path(tmp)/"x.csv",Path(tmp)/"x.json",m.digest(p))
if __name__=="__main__":unittest.main()
