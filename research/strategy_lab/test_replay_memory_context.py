"""Cross-generation integration: model context uses verified, frozen replay evidence."""
import json
import unittest
from pathlib import Path

from replay_memory import validate_memory
from strategy_plan import build_research_context,build_hypothesis_evidence

class LongTermDiagnosisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=json.loads(Path(__file__).with_name("fixtures").joinpath(
            "generation_005_shadow_diagnosis.json").read_text())
        cls.known={r["candidate_id"] for r in cls.raw["per_candidate"]}
        cls.verified=validate_memory(cls.raw,cls.known)

    def test_generation_seven_still_receives_generation_five(self):
        latest=[{"candidate":{"entry":"expression_v1"},
                 "profit_factor":.3,"trades":80,"max_drawdown":.12,
                 "net_pnl":-100,"diagnosis":{"primary_observation":"negative_realized_expectancy",
                     "realized_r":{"mean":-.3},
                     "trade_ledger":[{"secret":"never send raw ledger"}]}}]
        ctx=build_research_context(build_hypothesis_evidence(latest),
            ("expression_v1",),self.verified,[])
        self.assertEqual(ctx["completed_replay_memory"]["generation"],5)
        self.assertEqual(ctx["completed_replay_memory"]["source_run_id"],51839290743)
        self.assertEqual(ctx["candidate_count_in_context"],1)
        self.assertTrue(ctx["completed_replay_memory"]["shadow_not_for_promotion"])
        self.assertTrue(ctx["completed_replay_memory"]["observations_are_correlated"])
        self.assertNotIn("trade_ledger",json.dumps(ctx))
        self.assertNotIn("validation"," ".join(ctx["allowed_entries"]))

    def test_reject_unverified_promotion_evidence(self):
        with self.assertRaises(ValueError):
            build_research_context([],("expression_v1",),
                {"shadow_not_for_promotion":False},[])
        with self.assertRaises(ValueError):
            build_research_context([],("expression_v1",),None,[])

    def test_all_twelve_weak_candidates_included_without_cherry_picking(self):
        ctx=build_research_context([],("expression_v1",),self.verified,[])
        observations=ctx["completed_replay_memory"]["per_candidate"]
        self.assertEqual(len(observations),12)
        self.assertEqual(sum(x["shadow_trades"] for x in observations),2399)
        self.assertTrue(all(x["shadow_avg_r"]<0 and x["shadow_profit_factor"]<1
                            for x in observations))
        self.assertTrue(ctx["completed_replay_memory"]["observations_are_correlated"])

if __name__=="__main__":
    unittest.main()
