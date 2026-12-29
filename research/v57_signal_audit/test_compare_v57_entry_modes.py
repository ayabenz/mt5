"""Synthetic same-signal market vs zone execution comparator checks."""
import csv,tempfile
from pathlib import Path
from compare_v57_entry_modes import compare
def write(path,fields,rows):
 with open(path,"w",newline="",encoding="utf8") as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def test_zone_delayed_and_market_immediate():
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)
  fields=["kind","direction","tick_time_msc","phase","zone_low","zone_high","sl","tp1","tp2","setup_id","bar_time"]
  signal=dict(kind="MAIN",direction=1,tick_time_msc=1000,phase="ACTIVATED",
       zone_low="100.0",zone_high="100.4",sl="98.0",tp1="102.0",tp2="104.0",
       setup_id="S1",bar_time="test")
  write(p/"events.csv",fields,[signal])
  write(p/"levels.csv",fields,[signal])
  write(p/"ticks.csv",["time_msc","bid","ask"],[
   dict(time_msc=1000,bid=99.8,ask=100.0),
   dict(time_msc=1001,bid=100.5,ask=100.7),
   dict(time_msc=1002,bid=100.0,ask=100.2),
   dict(time_msc=1003,bid=102.2,ask=102.4),
   dict(time_msc=1004,bid=104.2,ask=104.4)])
  summary,variants=compare(p/"ticks.csv",p/"events.csv",p/"levels.csv",.01,24,.02,3.5,100)
  assert summary["market"]["entered"]==1
  assert summary["zone"]["entered"]==1
  assert variants["market"][0]["entry_msc"]==1001
  assert variants["zone"][0]["entry_msc"]==1002
  assert variants["market"][0]["status"]=="TP2"
  assert variants["zone"][0]["status"]=="TP2"
  assert variants["zone"][0]["net_r"]>variants["market"][0]["net_r"]
def test_zone_expired_no_fill():
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp);fields=["kind","direction","tick_time_msc","phase","zone_low","zone_high","sl","tp1","tp2","setup_id","bar_time"]
  signal=dict(kind="MAIN",direction=-1,tick_time_msc=1000,phase="ACTIVATED",
    zone_low="99",zone_high="99.5",sl="103",tp1="98",tp2="97",setup_id="S",bar_time="test")
  write(p/"events.csv",fields,[signal]);write(p/"levels.csv",fields,[signal])
  write(p/"ticks.csv",["time_msc","bid","ask"],[
   dict(time_msc=1000,bid=100,ask=100.2),
   dict(time_msc=1001,bid=100,ask=100.2),
   dict(time_msc=3600000*25+1001,bid=100.2,ask=100.4)])
  summary,variants=compare(p/"ticks.csv",p/"events.csv",p/"levels.csv",.01,24,.02,0,100)
  assert summary["market"]["entered"]==1
  assert summary["zone"]["entered"]==0
  assert variants["zone"][0]["status"]=="NO_ENTRY_TIMEOUT"
  assert variants["market"][0]["status"]=="TIMEOUT"
if __name__=="__main__":
 test_zone_delayed_and_market_immediate()
 test_zone_expired_no_fill()
 print("V57_PAIRED_ENTRY_SYNTHETIC_TESTS_PASS=2")
