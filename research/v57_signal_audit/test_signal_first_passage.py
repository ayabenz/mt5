#!/usr/bin/env python3
"""Synthetic causal order/SL/TP1/TP2 signal tests; not market outcomes."""
import csv,tempfile
from pathlib import Path
from analyze_signal_first_passage import main_engine

EVENT_FIELDS=["event_seq","tick_time_msc","kind","phase","direction","setup_id","bar_time","origin_id","sl","tp1","tp2"]
def dump(path,fields,rows):
 with open(path,"w",newline="") as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def test_order():
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)
  def ev(seq,kind,dir,sid,sl,tp1,tp2):
   return dict(event_seq=seq,tick_time_msc=1000,kind=kind,phase="ACTIVATED",
     direction=dir,setup_id=sid,bar_time="2025.03.03 01:00:00",origin_id="",
     sl=sl,tp1=tp1,tp2=tp2)
  dump(p/"events.csv",EVENT_FIELDS,[
    ev(1,"MAIN",1,"buy",98,102,104),
    ev(2,"COUNTER",-1,"sell",103,99,97)])
  dump(p/"ticks.csv",["time_msc","bid","ask"],[
    dict(time_msc=1000,bid=105,ask=105.2), # event tick: should not falsely hit TP2
    dict(time_msc=1001,bid=102.5,ask=102.7), # buy TP1
    dict(time_msc=1002,bid=97.5,ask=97.7)]) # buy SL, sell TP1
  summary,rows=main_engine(p/"ticks.csv",p/"events.csv",.01)
  assert summary["setups"]==2
  assert rows[0]["exit_status"]=="TP1_THEN_SL",rows[0]
  assert rows[0]["tp1_msc"]==1001
  assert rows[0]["sl_msc"]==1002
  assert rows[0]["tp2_msc"] is None
  assert rows[1]["exit_status"]=="CENSORED_END_OF_DATA"
  assert rows[1]["tp1_msc"]==1002
  assert rows[1]["first_level"]=="TP1"
def test_first_tick_buy_tp2_sell_sl():
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)
  dump(p/"events.csv",EVENT_FIELDS,[
    dict(event_seq=1,tick_time_msc=1000,kind="ALT",phase="ACTIVATED",direction=1,setup_id="b",
     bar_time="a",origin_id="x",sl=98,tp1=102,tp2=104),
    dict(event_seq=2,tick_time_msc=1000,kind="MAIN",phase="ACTIVATED",direction=-1,setup_id="s",
     bar_time="a",origin_id="",sl=103,tp1=99,tp2=97)])
  dump(p/"ticks.csv",["time_msc","bid","ask"],[
    dict(time_msc=1000,bid=100,ask=100.1),
    dict(time_msc=1001,bid=104.1,ask=104.2)])
  summary,rows=main_engine(p/"ticks.csv",p/"events.csv",.01)
  assert rows[0]["exit_status"]=="TP2_REACHED"
  assert rows[0]["tp1_msc"]==rows[0]["tp2_msc"]==1001
  assert rows[1]["exit_status"]=="SL_BEFORE_TP1"
  assert summary["early_warnings_excluded"]==0
def test_censored_without_first_tick():
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)
  dump(p/"events.csv",EVENT_FIELDS,[
    dict(event_seq=1,tick_time_msc=1000,kind="MAIN",phase="ACTIVATED",direction=1,setup_id="b",
      bar_time="a",origin_id="",sl=98,tp1=102,tp2=104)])
  dump(p/"ticks.csv",["time_msc","bid","ask"],[
    dict(time_msc=1000,bid=100,ask=100.1)])
  _,rows=main_engine(p/"ticks.csv",p/"events.csv",.01)
  assert rows[0]["exit_status"]=="CENSORED_END_OF_DATA"
  assert rows[0]["first_tick_msc"] is None
def test_exact_levels_from_asof():
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)
  ev=dict(event_seq=1,tick_time_msc=1000,kind="MAIN",phase="ACTIVATED",
    direction=1,setup_id="exact",bar_time="t",origin_id="",sl="98.00",tp1="102.00",tp2="104.00")
  dump(p/"events.csv",EVENT_FIELDS,[ev])
  dump(p/"levels.csv",["kind","direction","tick_time_msc","phase","sl","tp1","tp2"],
   [dict(kind="MAIN",direction=1,tick_time_msc=1000,phase="ACTIVATED",
    sl="97.996",tp1="102.004",tp2="104.003")])
  dump(p/"ticks.csv",["time_msc","bid","ask"],[
   dict(time_msc=1000,bid=101,ask=101.2),
   dict(time_msc=1001,bid=102.002,ask=102.1),
   dict(time_msc=1002,bid=104.01,ask=104.02)])
  summary,items=main_engine(p/"ticks.csv",p/"events.csv",.01,p/"levels.csv")
  assert summary["level_source"]=="P2_ASOF_EIGHT_DECIMAL_PARITY_VERIFIED"
  assert items[0]["tp1_msc"]==1002 # 102.002 is below precise TP1=102.004
  assert items[0]["exit_status"]=="TP2_REACHED"
  assert summary["max_p0_vs_p2_price_delta"]<=.005

if __name__=="__main__":
 test_order();test_first_tick_buy_tp2_sell_sl();test_censored_without_first_tick()
 print("V57_SIGNAL_FIRST_PASSAGE_SYNTHETIC_TESTS_PASS=3")
