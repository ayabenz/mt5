import json
import unittest

from g11_parameter_stability import (
    CHANNELS,VOLUME_THRESHOLDS,MIN_SHADOW_TRADES,
    aggregate,neighborhood,neighbor)
from research.g11_6.ablation import SOURCE,variants,candidate_id

class ParameterStabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=json.loads(SOURCE.read_text())["candidate"]
        cls.base=variants(cls.original)["A_buy_only"]
    def test_pre_registered_nine_neighbors(self):
        rows=neighborhood(self.base)
        self.assertEqual(len(rows),9)
        self.assertEqual(len({candidate_id(c) for c in rows.values()}),9)
        self.assertEqual(candidate_id(rows[(30,1.2)]),candidate_id(self.base))
        for (channel,volume),c in rows.items():
            self.assertEqual(c["exit"],self.base["exit"])
            self.assertEqual(c["sell_rule"],self.base["sell_rule"])
            self.assertEqual(c["buy_rule"]["args"][1]["right"]["value"],volume)
            self.assertEqual(next(i["period"] for i in c["indicators"] if i["kind"]=="donchian_high"),channel)
    def test_neighbor_does_not_mutate_base(self):
        frozen=json.dumps(self.base,sort_keys=True)
        neighbor(self.base,20,1.0)
        self.assertEqual(json.dumps(self.base,sort_keys=True),frozen)
        with self.assertRaises(ValueError):neighbor(self.base,31,1.2)
    def test_fail_closed_on_small_sample(self):
        sparse={f"x{i}":{"shadow_trades":19,"shadow_pf":2.} for i in range(9)}
        a=aggregate(sparse)
        self.assertEqual(a["cells_with_300_shadow_trades"],0)
        self.assertIsNone(a["positive_fraction_among_adequate"])
        self.assertFalse(a["parameter_stability_credit"])
    def test_adequate_samples_only(self):
        rows={f"x{i}":{"shadow_trades":MIN_SHADOW_TRADES,
                         "shadow_pf":1.1 if i<7 else .8} for i in range(9)}
        a=aggregate(rows)
        self.assertTrue(a["parameter_stability_credit"])
        rows["x0"]["shadow_trades"]=MIN_SHADOW_TRADES-1
        self.assertFalse(aggregate(rows)["parameter_stability_credit"])

if __name__=="__main__":unittest.main()
