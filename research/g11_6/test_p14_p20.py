"""P14-P20 regression tests: boundary guards, chronology, risk, parity and research abstention."""
import tempfile,unittest
from pathlib import Path
import numpy as np
import pandas as pd
from research.g11_6.p14_tick_archive import validate_month,inspect_csv,verify
from research.g11_6.p15_p16_tick_backtest import ExecutionConfig,simulate_ticks
from research.g11_6.p17_mql_parity import compare as parity_compare
from research.g11_6.p18_japanese_signals import closed_m5,signals_by_strategy,FROZEN_STRATEGIES
from research.g11_6.p19_p20_validation import MONTHS,training_coverage,fold_boundaries,frozen_candidate,validate_requested_period
from research.g11_6.p16_minlot_diagnostic import budget_diagnostic
from research.g11_6.p15_continuous_renko import ContinuousRenko
from research.g11_6.p15_month_replay import replay as replay_month
from research.g11_6.p14_coverage_audit import audit as audit_manifests

def sample():
    ts=pd.date_range("2024-03-05 08:00:00",periods=30,freq="min",tz="UTC")
    # Multiple Renko reversals; signal execution is next later observed tick.
    bid=[100.,101.,102.,101.,100.,99.,98.,99.,100.,101.]*3
    return pd.DataFrame({"bid":bid,"ask":[b+.2 for b in bid]},index=ts)

class ArchiveTests(unittest.TestCase):
    def test_month_restrictions(self):
        self.assertEqual(validate_month("2024-03"),("2024-03-01","2024-04-01"))
        for month in ("2022-12","2025-05","2026-02","2026-11","2024-3"):
            with self.assertRaises(ValueError):validate_month(month)
    def test_hash_manifest_and_crossed_quotes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"tick.csv";m=Path(d)/"manifest.json"
            p.write_text("timestamp,bidPrice,askPrice\n1709625600000,100,100.3\n1709625601000,101,101.3\n")
            x=inspect_csv(p,"2024-03")
            self.assertEqual(x["ticks"],2)
            import json
            m.write_text(json.dumps(x))
            self.assertEqual(verify(p,m)["raw_sha256"],x["raw_sha256"])
            p.write_text(p.read_text().replace("101.3","100.3"))
            with self.assertRaises(ValueError):verify(p,m)

class EngineTests(unittest.TestCase):
    def config(self,**updates):
        from dataclasses import replace
        return replace(ExecutionConfig(technical_only_no_news=True,
                        starting_equity=2_000_000.,brick_price=1.,
                        stop_bricks=2.,max_spread_price=.5,
                        session_start_utc=0,session_end_utc=24),
                       **updates)
    def test_news_explicit_and_risk_policy(self):
        with self.assertRaises(ValueError):simulate_ticks(sample(),ExecutionConfig())
        for kw in ({"risk_per_trade_pct":1.01},{"daily_dd_pct":5},{"total_dd_pct":11}):
            with self.assertRaises(ValueError):self.config(**kw).validate()
    def test_tick_entry_is_strictly_later(self):
        report=simulate_ticks(sample(),self.config(starting_equity=30_000_000.))
        self.assertTrue(report["training_only"])
        self.assertFalse(report["approved"])
        for trade in report["trade_ledger"]:
            self.assertGreater(pd.Timestamp(trade["entry_time"]),pd.Timestamp(trade["signal_time"]))
            self.assertLessEqual(trade["lot"],100)
        self.assertLessEqual(report["risk_pct"],1)
        self.assertLessEqual(report["daily_dd_limit_pct"],3)
    def test_minimum_lot_must_not_be_forced(self):
        report=simulate_ticks(sample(),self.config(starting_equity=1000))
        self.assertEqual(report["trades"],0)
        self.assertGreater(report["rejected"]["minlot"],0)
    def test_unsorted_and_bad_quotes_blocked(self):
        with self.assertRaises(ValueError):simulate_ticks(sample().iloc[::-1],self.config())
        bad=sample();bad.loc[bad.index[0],"ask"]=0
        with self.assertRaises(ValueError):simulate_ticks(bad,self.config())

class MinimumLotExplanationTests(unittest.TestCase):
    def test_base_equity_below_realistic_min_lot_risk_budget(self):
        config=ExecutionConfig(technical_only_no_news=True)
        d=budget_diagnostic(config)
        self.assertFalse(d["min_lot_eligible_under_config"])
        self.assertEqual(d["risk_budget_idr"],60000)
        self.assertGreater(d["minimum_lot_loss_idr"],d["risk_budget_idr"])
        self.assertFalse(d["recommend_deposit_or_raise_risk"])
    def test_higher_equity_does_not_change_risk_percentage(self):
        from dataclasses import replace
        config=replace(ExecutionConfig(technical_only_no_news=True),
                       starting_equity=10_000_000)
        d=budget_diagnostic(config)
        self.assertTrue(d["min_lot_eligible_under_config"])
        self.assertEqual(d["risk_pct"],1.0)

class ParityTests(unittest.TestCase):
    def test_missing_metaeditor_log_fails(self):
        self.assertFalse(parity_compare(sample(),"compiler 0 errors")["passed"])
    def test_exact_logged_tick_events(self):
        from research.g11_6.p7_tick_engine import tick_events
        data=sample()
        ticks=tick_events(data,2.)
        text="\n".join(f"JAPANESE_RENKO_TICK_EVENT;ms={x.timestamp.value//1_000_000};side={x.side};bricks={x.bricks};bid={x.bid:.5f}" for x in ticks)
        result=parity_compare(data,text)
        self.assertTrue(result["passed"],result)
        self.assertFalse(result.get("broker_execution_approved",False))

class StrategiesTests(unittest.TestCase):
    def test_candle_close_before_signal(self):
        t=sample()
        b=closed_m5(t)
        self.assertEqual(len(b),6)
        for name in FROZEN_STRATEGIES:
            out=signals_by_strategy(t,name,1.)
            self.assertTrue(all(pd.Timestamp(x["timestamp"]).tz is not None for x in out))
    def test_candle_prefix_invariance(self):
        t=sample()
        for kind in FROZEN_STRATEGIES:
            all_events=signals_by_strategy(t,kind,1.)
            short=signals_by_strategy(t.iloc[:20],kind,1.)
            self.assertEqual(short,[x for x in all_events if pd.Timestamp(x["timestamp"])<=t.index[20]])

class MonthlyReplayRegressionTests(unittest.TestCase):
    def test_all_four_hypothetical_diagnostics_are_research_only(self):
        import gzip,json
        with tempfile.TemporaryDirectory() as d:
            csv=Path(d)/"ticks.csv";gz=Path(d)/"ticks.csv.gz"
            source=sample()
            with csv.open("w") as out:
                out.write("timestamp,bidPrice,askPrice\n")
                for timestamp,bid,ask in source.itertuples(index=True,name=None):
                    out.write(f"{timestamp.value//1_000_000},{bid},{ask}\n")
            m=inspect_csv(csv,"2024-03")
            manifest=Path(d)/"manifest.json"
            manifest.write_text(json.dumps(m))
            with csv.open("rb") as src,gzip.open(gz,"wb") as dst:
                dst.write(src.read())
            result=replay_month(gz,manifest)
            self.assertEqual(len(result["results"]),4)
            self.assertFalse(result["strategy_approved"])
            self.assertTrue(result["hypothetical_equity_sensitivity_not_recommendation"])
            self.assertTrue(all(x["hypothetical_diagnostic_excluded_from_selection"]
                for x in result["results"]))

class ContinuousMonthTests(unittest.TestCase):
    def test_resumed_account_matches_uninterrupted_ticks(self):
        from dataclasses import replace
        config=replace(ExecutionConfig(technical_only_no_news=True),
            starting_equity=10_000_000.,brick_price=1.,
            session_start_utc=0,session_end_utc=24)
        sample_ticks=sample()
        records=[(int(ts.value//1_000_000),float(bid),float(ask))
                 for ts,bid,ask in sample_ticks.itertuples(index=True,name=None)]
        one=ContinuousRenko(config)
        for item in records:one.tick(*item)
        split=ContinuousRenko(config)
        for item in records[:16]:split.tick(*item)
        checkpoint=split.snapshot(["2024-03"],["a"*64])
        resumed=ContinuousRenko.resume(config,checkpoint)
        for item in records[16:]:resumed.tick(*item)
        self.assertEqual(one.state,resumed.state)
        self.assertGreater(one.state["signals"],0)
        self.assertFalse(one.snapshot(["2024-03"],["a"*64])["approved"])
    def test_checkpoint_refuses_validation_or_duplicated_month(self):
        config=ExecutionConfig(technical_only_no_news=True)
        engine=ContinuousRenko(config)
        for months in (["2025-05"],["2026-02"],["2024-03","2024-03"]):
            with self.assertRaises(ValueError):
                engine.snapshot(months,["a"*64]*len(months))
    def test_checkpoint_rejects_changed_broker_assumptions(self):
        from dataclasses import replace
        config=ExecutionConfig(technical_only_no_news=True)
        checkpoint=ContinuousRenko(config).snapshot(["2024-03"],["a"*64])
        with self.assertRaises(ValueError):
            ContinuousRenko.resume(replace(config,contract_oz=50.),checkpoint)

class GateTests(unittest.TestCase):
    def test_28_months_training_only(self):
        self.assertEqual(len(MONTHS),28)
        cov=training_coverage([])
        self.assertFalse(cov["ready_for_walk_forward"])
        self.assertEqual(len(cov["missing_months"]),28)
        self.assertEqual(len(fold_boundaries()),4)
    def test_validation_and_holdout_fail_closed(self):
        x=frozen_candidate({"strategy":"renko_tick"},{"training_only":True,"approved":False},
           {"passed":False},{"ready_for_walk_forward":False},{"training_only":True,"passed":False})
        self.assertFalse(x["independent_validation_permitted"])
        for start,end in (("2025-05-01","2026-02-01"),("2026-02-01","2026-11-30")):
            with self.assertRaises(ValueError):validate_requested_period(
                start+"T00:00:00+00:00",end+"T00:00:00+00:00",x)

if __name__=="__main__":unittest.main()
