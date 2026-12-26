import unittest
from strategy_plan import DEFAULT,generate_options,fallback,provider_daily_cooldown
from strategy_lab import validate,candidate_id,MAX_EXPERIMENTS
from strategy_publish import check
from strategy_plan import compact_diagnosis

class PlannerTests(unittest.TestCase):
    def test_candidate_search_space_not_static_study_catalog(self):
        self.assertGreater(len(list(generate_options())),100)
        self.assertNotEqual(fallback([],)[0]["entry"],"trend_breakout")
    def test_fallback_avoids_repetition(self):
        x,_=fallback([])
        y,_=fallback([{"candidate_id":candidate_id(x)}])
        self.assertNotEqual(candidate_id(x),candidate_id(y))
        g,_=fallback([{"candidate_id":candidate_id(x)}],("trend_retest",),{candidate_id(x)})
        self.assertEqual(g["entry"],"trend_retest")
        self.assertNotIn("code",g)
    def test_model_receives_diagnostic_evidence_not_raw_trades(self):
        d=compact_diagnosis({"primary_observation":"total_drawdown_halt",
                             "realized_r":{"mean":-0.4},
                             "exit_reasons":{"stop":8,"take":1},
                             "by_direction":{"buy":{"trades":5,"avg_r":-0.5}},
                             "trade_ledger":[{"secret":"never"}]},9)
        self.assertEqual(d["avg_r"],-0.4)
        self.assertNotIn("trade_ledger",d)
        self.assertIn("top_entry_hours",d)
        self.assertTrue(d.get("atr_terciles_not_for_selection",False))

    def test_fallback_deprioritizes_failed_shadow_families(self):
        history=[]
        family_memory={"by_family":{"volatility_squeeze_breakout":{},
                                    "liquidity_sweep_reversal":{}}}
        candidate,_=fallback(history,(
            "volatility_squeeze_breakout","liquidity_sweep_reversal",
            "trend_retest"),set(),family_memory)
        self.assertEqual(candidate["entry"],"trend_retest")

    def test_rate_limit_budget_is_not_retried_in_every_run(self):
        from datetime import datetime,timezone
        now=datetime(2026,12,26,4,0,tzinfo=timezone.utc)
        row={"provider_name":"nvidia","provider_category":"rate_limit",
             "proposed_at_utc":"2026-12-26T03:10:00+00:00"}
        self.assertTrue(provider_daily_cooldown([row],now))
        self.assertFalse(provider_daily_cooldown([row],
            datetime(2026,12,27,4,0,tzinfo=timezone.utc)))
        self.assertFalse(provider_daily_cooldown([row,{"provider_name":"nvidia","provider_category":"success",
            "proposed_at_utc":"2026-12-26T03:20:00+00:00"}],now))

    def test_old_provider_limit_not_applied_to_nvidia(self):
        from datetime import datetime,timezone
        now=datetime(2026,12,26,4,0,tzinfo=timezone.utc)
        old={"provider_name":"quotum","provider_category":"rate_limit",
             "proposed_at_utc":"2026-12-26T03:10:00+00:00"}
        self.assertFalse(provider_daily_cooldown([old],now))

    def test_publish_training_gate(self):
        c=validate({**DEFAULT,"entry":"trend_retest"})
        plan={"candidate_id":candidate_id(c),"candidate":c,"hypothesis":"Test baseline",
             "origin":"bounded_fallback","experiment_sequence":1,"experiment_budget":MAX_EXPERIMENTS,
             "generation":2,"campaign_started_at_utc":"2026-12-25T01:00:00+00:00"}
        report={"candidate_id":candidate_id(c),"candidate":c,"training_only":True,
             "validation_evaluated":False,"holdout_evaluated":False,
             "strategy_approved":False,"risk_parameters_modified":False,
             "training_start":"2023-01-01","training_end_exclusive":"2025-05-01",
             "data_sha256":{str(y)+".parquet":"0"*64 for y in (2023,2024,2025)},
             "risk_policy":{"risk_per_trade_pct":2.0,"daily_dd_pct":5.0,"max_total_dd_pct":10.0},
             "training_m1_bars":800000,"independent_training_years":{str(y):{} for y in (2023,2024,2025)},
             "technical_only_no_historical_news":True,"no_mt5_tick_parity":True,
             "baseline":{},"candidate_result":{"trades":0},
             "diagnosis":{"schema_version":1,"trade_count":0,"training_only":True,
                          "cannot_establish_causality":True},
             "low_risk_diagnostic":{"schema_version":1,"shadow_only":True,
               "training_only":True,"not_for_strategy_promotion":True,
               "non_executable_fractional_lots":True,
               "risk_per_trade_pct":0.1,"drawdown_limits_enforced":False,
               "same_frozen_signals":True,"same_execution_costs":True,
               "observed_start":"2023-01-01",
               "observed_end_exclusive":"2025-05-01",
               "result":{"trades":0,"diagnostic_only":True,
                 "shadow_fractional_lots":True,"risk_per_trade_pct":0.1,
                 "drawdown_limits_enforced":False,
                 "valid_for_ea_promotion":False,
                 "evaluated_to_end_of_input":True,
                 "halted_by_total_dd":False},
               "diagnosis":{"schema_version":1,"trade_count":0,
                   "training_only":True,"cannot_establish_causality":True}},
             "execution_cost_stress":{"commission_usd_per_lot_side":7.0,
                 "slippage_usd_per_oz":0.10,"same_frozen_signals":True,
                 "training_only":True,"result":{}},
             "research_note":"Research only"}
        self.assertFalse(check(plan,report)["strategy_approved"])
        shadow=report["low_risk_diagnostic"]
        shadow["not_for_strategy_promotion"]=False
        with self.assertRaises(ValueError):check(plan,report)
        shadow["not_for_strategy_promotion"]=True
        shadow["result"]["valid_for_ea_promotion"]=True
        with self.assertRaises(ValueError):check(plan,report)
        shadow["result"]["valid_for_ea_promotion"]=False
        report["execution_cost_stress"]["same_frozen_signals"]=False
        with self.assertRaises(ValueError):check(plan,report)
        report["execution_cost_stress"]["same_frozen_signals"]=True
        report["risk_policy"]["risk_per_trade_pct"]=1.0
        with self.assertRaises(ValueError):check(plan,report)
        report["risk_policy"]["risk_per_trade_pct"]=2.0
        report["validation_evaluated"]=True
        with self.assertRaises(ValueError):check(plan,report)

if __name__=="__main__":unittest.main()
