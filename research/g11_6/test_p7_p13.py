"""P7-P13 deterministic regression tests; no broker connectivity required."""
import tempfile
import unittest
from pathlib import Path
import pandas as pd
from research.g11_6.p7_tick_engine import TickRenko,tick_events,first_m5_open_after_event
from research.g11_6.p8_p10_risk_gate import BrokerLotSpec,volume_from_risk,promotion_gate
from research.g11_6.p9_matched_costs import reconcile,load_ledger

class TickEngineTests(unittest.TestCase):
    def test_causal_prefix_and_first_eligible_tick(self):
        idx=pd.date_range("2024-03-05 00:00:00",periods=9,freq="1min",tz="UTC")
        prices=[100.,101.,102.,101.,100.,99.,98.,97.,96.]
        ticks=pd.DataFrame({"bid":prices,"ask":[x+.3 for x in prices]},index=idx)
        events=tick_events(ticks,1.)
        self.assertEqual(len(events),1)
        self.assertEqual(events[0].timestamp,idx[4])
        for n in (5,6,7,8):
            p=tick_events(ticks.iloc[:n],1.)
            self.assertEqual(p,[x for x in events if x.timestamp<=idx[n-1]])
        nxt=first_m5_open_after_event(events[0],ticks)
        self.assertEqual(nxt["first_eligible_tick"],idx[5].isoformat())
    def test_reject_backdated_and_crossed_ticks(self):
        r=TickRenko()
        t=pd.Timestamp("2024-03-05",tz="UTC")
        self.assertIsNone(r.update(t,100.,101.))
        with self.assertRaises(ValueError):r.update(t-pd.Timedelta(seconds=1),100.,101.)
        with self.assertRaises(ValueError):r.update(t,102.,101.)
    def test_reset_after_outage(self):
        r=TickRenko(1.)
        t=pd.Timestamp("2024-03-05",tz="UTC")
        r.update(t,100.,101.)
        r.update(t+pd.Timedelta(minutes=1),102.,103.)
        self.assertIsNone(r.update(t+pd.Timedelta(days=4),99.,100.))
        self.assertEqual(r.segment,1)
        self.assertEqual(r.direction,0)

class RiskGateTests(unittest.TestCase):
    def setUp(self):
        self.s=BrokerLotSpec(.01,.01,100,.01,1.,7.)
    def test_minimum_lot_skip(self):
        self.assertEqual(volume_from_risk(1000,2000.,1990.,1,self.s),0)
        self.assertGreater(volume_from_risk(50000,2000.,1990.,1,self.s),0)
    def test_unsafe_direction_rejected(self):
        with self.assertRaises(ValueError):
            volume_from_risk(50000,2000.,2010.,1,self.s)
    def test_promotion_rejects_misleading_legacy_flag(self):
        r={"valid_for_ea_promotion":True,"diagnostic_only":False,
           "drawdown_limits_enforced":True,"profit_factor":2.5,
           "trades":500,"max_equity_drawdown_estimate":.02,
           "halted_by_total_dd":False,"open_position_at_end":False}
        decision=promotion_gate(r,tick_parity=False,mql_parity=False,
          independent_validation=False,historical_news=False,broker_parity=False)
        self.assertFalse(decision["approved"])
        self.assertIn("tick_parity_missing",decision["blockers"])
    def test_missing_evidence_fails_closed(self):
        self.assertFalse(promotion_gate(None,tick_parity=False,mql_parity=False,
          independent_validation=False,historical_news=False,broker_parity=False)["approved"])

class MatchedCostsTests(unittest.TestCase):
    def test_population_diff_not_called_cost_isolation(self):
        a=pd.DataFrame([dict(entry="2024-01-01T00:00:00+00:00",exit="2024-01-01T00:01:00+00:00",direction=1,lot=.01,pnl_idr=10.,reason="take")])
        b=a.copy();b.loc[0,"pnl_idr"]=8.
        r,matched=reconcile(a,b)
        self.assertEqual(r["same_entry_exit_and_lot"],1)
        self.assertEqual(r["strictly_matched_stress_minus_primary_idr"],-2.)
        self.assertFalse(r["cost_effect_isolated"])
        b.loc[0,"lot"]=.02
        r,_=reconcile(a,b)
        self.assertEqual(r["same_entry_exit_and_lot"],0)
    def test_empty_ledger(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"empty.csv";p.write_text("")
            self.assertEqual(len(load_ledger(p)),0)

if __name__=="__main__":unittest.main()
