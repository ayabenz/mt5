import json
import unittest
from successor_price_action import successors,KINDS
from research.g11_6.ablation import SOURCE,variants,candidate_id

class SuccessorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=json.loads(SOURCE.read_text())["candidate"]
        cls.rows=successors(cls.original)
    def test_unique_and_unmodified_baseline(self):
        self.assertEqual(len(self.rows),7)
        self.assertEqual(len({candidate_id(c) for c in self.rows.values()}),7)
        baseline=variants(self.original)["A_buy_only"]
        self.assertEqual(candidate_id(self.rows["A_buy_only"]),candidate_id(baseline))
    def test_one_pattern_and_direction_per_hypothesis(self):
        for label,bull,bear in KINDS:
            for suffix in ("raw","h1_trend"):
                c=self.rows[f"{label}_{suffix}"]
                self.assertEqual(c["indicators"][0]["kind"],bull)
                self.assertEqual(c["indicators"][1]["kind"],bear)
                self.assertEqual(c["exit"],{"sl_atr":2.0,"reward_risk":2.5})
                self.assertEqual(len(c["indicators"]),3 if suffix=="h1_trend" else 2)
                if suffix=="h1_trend":
                    self.assertEqual(c["indicators"][-1]["frame"],"H1")
                    self.assertEqual(c["buy_rule"]["op"],"and")
                    self.assertEqual(c["sell_rule"]["op"],"and")
                else:
                    self.assertEqual(c["buy_rule"]["op"],"gt")
                    self.assertEqual(c["sell_rule"]["op"],"gt")
    def test_no_executable_source_or_future_ref(self):
        for name,c in self.rows.items():
            if name=="A_buy_only":continue
            text=json.dumps(c)
            self.assertNotIn("lag",text)
            self.assertNotIn("exec",text)
            self.assertNotIn("eval",text)

if __name__=="__main__":unittest.main()
