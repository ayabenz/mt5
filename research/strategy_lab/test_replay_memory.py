import copy
import unittest
from replay_memory import validate_memory,load_memory
import json
import base64
from pathlib import Path

class ReplayMemoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.memory=json.loads(Path(__file__).with_name("fixtures").joinpath("generation_005_shadow_diagnosis.json").read_text())
        cls.ids={x["candidate_id"] for x in cls.memory["per_candidate"]}

    def test_verified_historical_context(self):
        context=validate_memory(self.memory,self.ids)
        self.assertEqual(context["generation"],5)
        self.assertTrue(context["observations_are_correlated"])
        self.assertTrue(context["shadow_not_for_promotion"])
        self.assertEqual(context["observed_trades_overlapping"],2399)

    def test_reject_unrelated_candidate(self):
        mutated=copy.deepcopy(self.memory)
        mutated["per_candidate"][0]["candidate_id"]="f"*20
        with self.assertRaises(ValueError):validate_memory(mutated,self.ids)

    def test_reject_holdout_and_promotion(self):
        for field,value in (("holdout_evaluated",True),("shadow_not_for_promotion",False),
                            ("historical_replay_mismatch_count",1),
                            ("shadow_risk_pct",2.0)):
            mutated=copy.deepcopy(self.memory)
            mutated[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                validate_memory(mutated,self.ids)

    def test_reject_accounting_and_rollup_tamper(self):
        mutated=copy.deepcopy(self.memory)
        mutated["per_candidate"][0]["stop"]+=1
        with self.assertRaises(ValueError):validate_memory(mutated,self.ids)
        mutated=copy.deepcopy(self.memory)
        mutated["by_family"]["volatility_squeeze_breakout"]["weighted_avg_r"]=1.2
        with self.assertRaises(ValueError):validate_memory(mutated,self.ids)

    def test_fetched_data_is_read_only_trusted_snapshot(self):
        encoded=base64.b64encode(json.dumps(self.memory).encode()).decode()
        def fetch(path):
            self.assertEqual(path,"repos/ayabenz/mt5/contents/research/strategy_memory/generation_005_shadow_diagnosis.json?ref=ea-ci")
            return {"encoding":"base64","content":encoded}
        self.assertEqual(load_memory(fetch,self.ids)["source_run_id"],51839290743)

if __name__=="__main__":
    unittest.main()
