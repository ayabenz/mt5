#!/usr/bin/env python3
"""Synthetic invariant tests; never considered market performance."""
import csv,json,tempfile,types
from pathlib import Path
from simulate_p1_fills import simulate
from audit_tick_m5 import replay

def csv_write(path,fields,rows):
    with open(path,"w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def test_buy_entry_and_stop():
    with tempfile.TemporaryDirectory() as directory:
        d=Path(directory)
        base=1_741_564_800_000
        meta=d/"meta.csv"
        csv_write(meta,["symbol","volume_min","volume_max","volume_step","tick_size",
           "profit_1lot_for_price_1","currency_account"],[dict(symbol="TEST",volume_min="0.01",
           volume_max="10",volume_step="0.01",tick_size="0.01",profit_1lot_for_price_1="100",currency_account="USD")])
        events=d/"events.csv"
        csv_write(events,["event_seq","tick_time_msc","phase","kind","setup_id","direction",
             "zone_low","zone_high","sl","tp2"],[
             dict(event_seq="1",tick_time_msc=str(base+500),phase="ACTIVATED",kind="MAIN",setup_id="s1",
                  direction="1",zone_low="2000",zone_high="2001",sl="1998",tp2="2006"),
             dict(event_seq="2",tick_time_msc=str(base+500),phase="CREATED_AWAY",kind="MAIN",setup_id="s1",
                  direction="1",zone_low="2000",zone_high="2001",sl="1998",tp2="2006")])
        ticks=d/"ticks.csv"
        csv_write(ticks,["time_msc","bid","ask"],[
            dict(time_msc=base,bid="2001.4",ask="2001.6"),
            dict(time_msc=base+500,bid="2001.4",ask="2001.6"),
            dict(time_msc=base+600,bid="2000.4",ask="2000.6"),
            dict(time_msc=base+700,bid="1997.5",ask="1997.7")])
        a=types.SimpleNamespace(ticks=str(ticks),events=str(events),metadata=str(meta),
            checkpoint=str(d/"checkpoint.json"),report=str(d/"report.json"),resume=False,
            capital=10000,risk=.01,daily_dd=.03,max_dd=.10,slippage=0.,
            commission_per_lot=0.,checkpoint_interval=2)
        result=simulate(a)
        assert result["closed_trades"]==1, result
        assert result["trades"][0]["reason"]=="SL",result
        assert result["trades"][0]["entry_msc"]==base+600
        assert result["trades"][0]["initial_risk"]<=100+1e-8
        assert (d/"checkpoint.json").exists()
        a.resume=True
        resumed=simulate(a)
        assert resumed["closed_trades"]==result["closed_trades"],(resumed,result)
        assert resumed["equity_end_realized"]==result["equity_end_realized"]
        assert resumed["quote_count"]==result["quote_count"]
        m5=replay(ticks)
        assert m5["ticks"]==4 and m5["nonempty_m5_bars"]==1,m5

def test_below_min_lot():
    with tempfile.TemporaryDirectory() as directory:
        d=Path(directory)
        meta=d/"meta.csv"
        csv_write(meta,["symbol","volume_min","volume_max","volume_step","tick_size","profit_1lot_for_price_1","currency_account"],
           [dict(symbol="TEST",volume_min="1",volume_max="10",volume_step="1",tick_size=".01",profit_1lot_for_price_1="100",currency_account="USD")])
        ev=d/"e.csv"
        csv_write(ev,["event_seq","tick_time_msc","phase","kind","setup_id","direction","zone_low","zone_high","sl","tp2"],[
           dict(event_seq=1,tick_time_msc=1000,phase="ACTIVATED",kind="MAIN",setup_id="s",direction=1,zone_low=1999,zone_high=2001,sl=1900,tp2=2200),
           dict(event_seq=2,tick_time_msc=1000,phase="CREATED_IN_ZONE",kind="MAIN",setup_id="s",direction=1,zone_low=1999,zone_high=2001,sl=1900,tp2=2200)])
        ticks=d/"t.csv"
        csv_write(ticks,["time_msc","bid","ask"],[dict(time_msc=1000,bid=2000,ask=2000.2),dict(time_msc=2000,bid=2000,ask=2000.2)])
        a=types.SimpleNamespace(ticks=str(ticks),events=str(ev),metadata=str(meta),
            checkpoint=str(d/"c.json"),report=str(d/"r.json"),resume=False,
            capital=10000,risk=.01,daily_dd=.03,max_dd=.10,slippage=0.,
            commission_per_lot=0.,checkpoint_interval=2)
        result=simulate(a)
        assert result["closed_trades"]==0 and result["reasons"].get("below_min_lot")==1,result

if __name__=="__main__":
    test_buy_entry_and_stop()
    test_below_min_lot()
    print("P1_SYNTHETIC_TESTS_PASS=2")
