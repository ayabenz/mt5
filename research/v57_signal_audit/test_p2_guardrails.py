"""Fail-closed historic-news, DST, and broker tick-grid synthetic tests."""
import tempfile,csv,types,json
from pathlib import Path
from news_guard import USDNews
from simulate_p1_fills import simulate

def write(path,header,rows):
    with path.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=header);w.writeheader();w.writerows(rows)
def test_pinned_news():
    root=Path(__file__).resolve().parent
    csvpath=root/"calendar/mt5_usd_high_2025_03.csv"
    proof=root/"calendar/mt5_usd_high_2025_03_proof.json"
    news=USDNews(csvpath,proof)
    assert len(news.events)==42
    assert news.completeness=="VERIFIED_ALL_METAQUOTES_USD_HIGH_MARCH2025"
    anchors=news.describe()
    assert any(x["category"]=="Nonfarm Payrolls" and x["utc"].startswith("2025-03-07T13:30:00") for x in anchors)
    assert any(x["category"]=="CPI m/m" and x["utc"].startswith("2025-03-12T12:30:00") for x in anchors)
    assert any(x["category"]=="Fed Interest Rate Decision" and x["utc"].startswith("2025-03-19T18:00:00") for x in anchors)
    t=next(t for t,r in news.events if r["category"]=="CPI m/m")
    assert news.blocked(t-60*60*1000) and news.blocked(t+30*60*1000)
    assert not news.blocked(t-61*60*1000)
def test_broker_risk():
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        meta=d/"meta.csv"
        write(meta,["symbol","volume_min","volume_max","volume_step","tick_size","point",
              "trade_mode","order_mode","stops_level","profit_1lot_for_price_1","currency_account"],[
             dict(symbol="TEST",volume_min=".01",volume_max="10",volume_step=".01",tick_size=".01",
                 point=".01",trade_mode="4",order_mode="127",stops_level="10",
                 profit_1lot_for_price_1="100",currency_account="USD")])
        ev=d/"events.csv"
        write(ev,["event_seq","tick_time_msc","phase","kind","setup_id","direction",
            "zone_low","zone_high","sl","tp2"],[
            dict(event_seq=1,tick_time_msc=1000,phase="ACTIVATED",kind="MAIN",setup_id="setup",direction=1,
                 zone_low=2000,zone_high=2001,sl="1998.003",tp2="2005.001"),
            dict(event_seq=2,tick_time_msc=1000,phase="CREATED_AWAY",kind="MAIN",setup_id="setup",direction=1,
                 zone_low=2000,zone_high=2001,sl="1998.003",tp2="2005.001")])
        ticks=d/"ticks.csv"
        write(ticks,["time_msc","bid","ask"],[
            dict(time_msc=1000,bid="2001.2",ask="2001.4"),
            dict(time_msc=2000,bid="2000.2",ask="2000.4"),
            dict(time_msc=3000,bid="1997.8",ask="1998.0")])
        a=types.SimpleNamespace(ticks=str(ticks),events=str(ev),metadata=str(meta),checkpoint=str(d/"cp.json"),
            resume=False,capital=10000,risk=.01,daily_dd=.03,max_dd=.10,slippage=0.,
            commission_per_lot=3.5,checkpoint_interval=2,require_broker_rules=True,
            require_news=False,require_exhaustive_news=False,news_csv=None,news_coverage=None,
            dynamic_risk_file=None)
        r=simulate(a)
        assert r["closed_trades"]==1,r
        trade=r["trades"][0]
        assert abs(trade["sl"]-1998.00)<1e-6,trade
        assert abs(trade["tp"]-2005.01)<1e-6,trade
        assert trade["initial_risk"]<=100+1e-7,trade
        a.require_news=True
        try:simulate(a)
        except ValueError as exc: assert "NEWS_FILTER_FAIL_CLOSED" in str(exc)
        else:raise AssertionError("Missing news silently enabled")
if __name__=="__main__":
    test_pinned_news();test_broker_risk()
    print("P2_NEWS_AND_BROKER_UNIT_TESTS_PASS=2")
