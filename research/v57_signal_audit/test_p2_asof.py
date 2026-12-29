"""Synthetic tests for P2 as-of replay; no claim of market parity."""
import tempfile,csv
from pathlib import Path
from replay_v57_p2_asof import validate_asof,Replay,compare
def row(decision,backfill=0):
    r={"bar_close_s":str(decision),"observed_tick_msc":str(decision*1000+20),
       "backfilled":str(backfill),"m5_open_s":str(decision-300),
       "m5_o":"3000.0","m5_h":"3001.0","m5_l":"2999.3","m5_c":"3000.5",
       "m5_prev_o":"3000.6","m5_prev_c":"3000.0","rsi5_prev":"55"}
    for tf,sec in [("m5",300),("m15",900),("m30",1800),("h1",3600),("h4",14400),("d1",86400)]:
        open_=(decision//sec)*sec-sec
        if open_+sec>decision:open_-=sec
        r.update({tf+"_closed_open":str(open_),tf+"_shift":"1",tf+"_close":"3000.5",
                 tf+"_ema_fast":"3000.0",tf+"_ema_slow":"2999.0",
                 tf+"_rsi":"56",tf+"_adx":"27",tf+"_pdi":"30",tf+"_mdi":"15",tf+"_atr":"2"})
    for tf in ("m30","h1","h4","d1"):
        r[tf+"_support"]="2950";r[tf+"_resistance"]="3050"
    return r
def test_asof_and_signals():
    d=1741564800
    r=row(d)
    assert validate_asof([r])==0
    e=Replay(.01);e.on_bar(r,d*1000+20,3000.25,3000.45)
    assert e.counts[("MAIN","ACTIVATED")]==1,e.events
    assert e.counts[("EARLY","WARNING")]==1,e.events
    assert e.main is not None
    assert e.main.sl < e.main.lo < e.main.hi < e.main.tp2
    r2=row(d+300)
    assert validate_asof([r,r2])==0
    r2["m15_closed_open"]=str(d+200)
    try:validate_asof([r,r2])
    except ValueError as exc:assert "LOOKAHEAD" in str(exc)
    else:raise AssertionError("Lookahead allowed")
def test_parity_diff_fail():
    p=[dict(kind="MAIN",direction=1,phase="ACTIVATED",tick_time_msc=100)]
    x=[dict(kind="MAIN",direction=1,phase="ACTIVATED",tick_time_msc=101)]
    m=compare(p,x)
    assert m["matched"]==0 and m["missing"]==1 and m["extra"]==1
if __name__=="__main__":
    test_asof_and_signals()
    test_parity_diff_fail()
    print("P2_ASOF_UNIT_TESTS_PASSED=2")
