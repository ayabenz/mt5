import unittest
from structural_research import reviewed_programs,select_research_fallback,select_champion
from strategy_lab import candidate_id

class NovelResearchTests(unittest.TestCase):
    def test_structurally_novel_safe_candidates(self):
        programs=list(reviewed_programs())
        self.assertGreaterEqual(len(programs),5)
        self.assertEqual(len({candidate_id(x) for x in programs}),len(programs))
        self.assertTrue(all(x["entry"]=="expression_v1" for x in programs))

    def test_fallback_prefers_structural_novelty(self):
        p,_=select_research_fallback([],("expression_v1","trend_retest"),set())
        self.assertEqual(p["entry"],"expression_v1")
        used={candidate_id(x) for x in reviewed_programs()}
        p,_=select_research_fallback([],("expression_v1","trend_retest"),used)
        self.assertEqual(p["entry"],"trend_retest")

    def test_frozen_grammar_is_respected(self):
        p,_=select_research_fallback([],("trend_retest",),set())
        self.assertEqual(p["entry"],"trend_retest")
        with self.assertRaises(ValueError):
            select_research_fallback([],(),set())

    def test_champion_ranks_shadow_evidence_not_nominal_pf(self):
        a=list(reviewed_programs())
        def row(i,mean,n):
            return {"candidate":a[i],"shadow":{"result":{"trades":n,
                    "max_equity_drawdown_estimate":.03},
                    "diagnosis":{"realized_r":{"mean":mean}}}}
        winner=select_champion([row(0,-.2,500),row(1,-.05,500),
                                 row(2,1.0,4)])
        self.assertEqual(candidate_id(winner),candidate_id(a[1]))
        self.assertIsNone(select_champion([row(0,.4,3)]))

if __name__=="__main__":
    unittest.main()
