import copy
import json
import unittest

from structural_entries import comparisons
from research.g11_6.ablation import SOURCE,variants,candidate_id

class StructuralTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=json.loads(SOURCE.read_text())["candidate"]
    def test_candidate_counts_and_isolation(self):
        original=copy.deepcopy(self.base)
        rows=comparisons(self.base)
        self.assertEqual(len(rows),7)
        self.assertEqual(len({candidate_id(x) for x in rows.values()}),7)
        self.assertEqual(self.base,original)
        base=variants(self.base)["A_buy_only"]
        self.assertEqual(candidate_id(rows["A_buy_only"]),candidate_id(base))
        for c in rows.values():
            self.assertEqual(c["sell_rule"],base["sell_rule"])
            self.assertEqual(c["exit"],base["exit"])
            self.assertEqual(c["buy_rule"]["args"][:2],base["buy_rule"]["args"][:2])
    def test_drop_ema_cross_preserves_donchian_volume(self):
        c=comparisons(self.base)["N_donchian_volume"]
        self.assertEqual(len(c["buy_rule"]["args"]),2)
        self.assertNotIn("ema_cross",json.dumps(c))
    def test_higher_tf_indicators_are_closed(self):
        rows=comparisons(self.base)
        for name,tf in [("Q_rsi_M15_52","M15"),("R_rsi_H1_52","H1"),("S_roc_H1_positive","H1")]:
            self.assertEqual(rows[name]["indicators"][-1]["frame"],tf)
            self.assertEqual(rows[name]["buy_rule"]["args"][-1]["op"],"gt")

if __name__=="__main__":unittest.main()
