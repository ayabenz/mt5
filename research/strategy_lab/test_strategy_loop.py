import unittest
from strategy_plan import DEFAULT,generate_options,fallback
from strategy_lab import validate,candidate_id,MAX_EXPERIMENTS
from strategy_publish import check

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
             "baseline":{},"candidate_result":{},"research_note":"Research only"}
        self.assertFalse(check(plan,report)["strategy_approved"])
        report["risk_policy"]["risk_per_trade_pct"]=1.0
        with self.assertRaises(ValueError):check(plan,report)
        report["risk_policy"]["risk_per_trade_pct"]=2.0
        report["validation_evaluated"]=True
        with self.assertRaises(ValueError):check(plan,report)

if __name__=="__main__":unittest.main()
