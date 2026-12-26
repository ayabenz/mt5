import copy
import json
import unittest
from unittest.mock import patch
import pandas as pd
from entry_funnel import PREDICATES,COMBINATIONS,only_buy,generate
from research.g11_6.ablation import SOURCE,variants,candidate_id

class EntryFunnelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=variants(json.loads(SOURCE.read_text())["candidate"])["A_buy_only"]
    def test_filter_combinations_are_frozen(self):
        frozen=json.dumps(self.base,sort_keys=True)
        self.assertEqual(len(COMBINATIONS),7)
        for names in COMBINATIONS:
            program=only_buy(self.base,names)
            self.assertEqual(program["sell_rule"],self.base["sell_rule"])
            self.assertEqual(program["exit"],self.base["exit"])
        self.assertEqual(json.dumps(self.base,sort_keys=True),frozen)
        self.assertEqual(candidate_id(only_buy(self.base,PREDICATES)),candidate_id(self.base))
    def test_invalid_atoms_rejected(self):
        for bad in ((),("invalid",),("ema_cross","ema_cross")):
            with self.assertRaises(ValueError):
                only_buy(self.base,bad)
    def test_funnel_monotonic_counts(self):
        idx=pd.date_range("2024-01-01",periods=5,freq="5min",tz="UTC")
        frame=pd.DataFrame(index=idx)
        def fake_signals(_frame,candidate):
            count=len(candidate["buy_rule"].get("args",[1]))
            return pd.DataFrame({"signal":[1 if x < 5-count else 0 for x in range(5)]},index=idx)
        with patch("entry_funnel.strategy_signals",side_effect=fake_signals):
            result=generate(frame,self.base)
        self.assertEqual(len(result["results"]),7)
        self.assertEqual(result["results"]["__".join(PREDICATES)]["eligible_signal_candles"],2)
        self.assertFalse(result["strategy_approved"])
        self.assertTrue(result["training_only"])

if __name__=="__main__":unittest.main()
