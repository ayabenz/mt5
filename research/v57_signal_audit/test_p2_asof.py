"""Synthetic tests for P2 as-of replay; no claim of market parity."""
import tempfile,csv
from pathlib import Path
from replay_v57_p2_asof import validate_asof,Replay,compare,replay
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

def test_backfill_replays_closed_bar_without_lookahead():
    d=1741564800
    first=row(d);second=row(d+300,1);third=row(d+600)
    # The first and third bars have no aligned trend; only delayed closed second bar does.
    for r in (first,third):
        r["m5_ema_fast"]="2998.0";r["m5_ema_slow"]="2999.0"
    second["observed_tick_msc"]=third["observed_tick_msc"]
    snapshots=[first,second,third]
    assert validate_asof(snapshots)==1
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)/"ticks.csv"
        with p.open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=["time_msc","bid","ask"]);w.writeheader()
            w.writerow({"time_msc":first["observed_tick_msc"],"bid":"3000.2","ask":"3000.4"})
            w.writerow({"time_msc":third["observed_tick_msc"],"bid":"3000.2","ask":"3000.4"})
        only_latest,_,skipped=replay(p,snapshots,"parity",.01)
        all_closed,_,not_skipped=replay(p,snapshots,"full",.01)
        assert skipped==1 and not_skipped==0
        assert all_closed.counts[("MAIN","ACTIVATED")]>only_latest.counts[("MAIN","ACTIVATED")]

def test_june_stop_boundary_uses_unrounded_quote():
    from replay_v57_p2_asof import Setup
    # June source oracle: SL=3355.49255996; raw ask can cross while a 2dp
    # export of the same value truncates the signal to 3355.49.
    stop=3355.49255996
    raw_ask=3355.493
    rounded_ask=float(f"{raw_ask:.2f}")
    assert raw_ask>=stop and rounded_ask<stop
    engine=Replay(.01)
    engine.main=Setup(kind="MAIN",direction=-1,born=1,activated=1000,
                      lo=3349.37,hi=3350.90,sl=stop,tp1=3343.25,
                      tp2=3338.35,initially_far=True,sid="june-original")
    engine.on_tick(2000,raw_ask-.16,raw_ask)
    assert engine.main is None
    assert engine.counts[("MAIN","SL_NO_FILL")]==1

if __name__=="__main__":
    test_asof_and_signals()
    test_parity_diff_fail()
    test_backfill_replays_closed_bar_without_lookahead()
    test_june_stop_boundary_uses_unrounded_quote()
    print("P2_ASOF_UNIT_TESTS_PASSED=4")
