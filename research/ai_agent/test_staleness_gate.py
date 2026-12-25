import unittest
from staleness_gate import evaluate, fingerprint

class FreshnessTests(unittest.TestCase):
    def test_first_run_runs_model(self):
        self.assertTrue(evaluate("a"*64,{"metrics":[]},[])["changed"])
    def test_exact_repeat_skips(self):
        evidence={"metrics":[{"x":1}]}
        prior={"sha":"a"*64,"run_id":123,"evidence_sha256":fingerprint(evidence),
               "outcomes":{"model_step":"success"}}
        result=evaluate("a"*64,evidence,[prior])
        self.assertFalse(result["changed"])
        self.assertEqual(result["reused_run"],123)
    def test_new_commit_forces_reanalysis(self):
        ev={"metrics":[]}
        prior={"sha":"a"*64,"evidence_sha256":fingerprint(ev),
               "outcomes":{"model_step":"success"}}
        self.assertTrue(evaluate("b"*64,ev,[prior])["changed"])
    def test_prior_failed_model_not_reused(self):
        ev={"metrics":[]}
        prior={"sha":"a"*64,"evidence_sha256":fingerprint(ev),
               "outcomes":{"model_step":"failure"}}
        self.assertTrue(evaluate("a"*64,ev,[prior])["changed"])
    def test_different_evidence_reanalyzes(self):
        ev={"metrics":[1]}
        prior={"sha":"a"*64,"evidence_sha256":fingerprint({"metrics":[2]}),
               "outcomes":{"model_step":"success"}}
        self.assertTrue(evaluate("a"*64,ev,[prior])["changed"])
