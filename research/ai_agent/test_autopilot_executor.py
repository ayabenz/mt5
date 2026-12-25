import unittest
from autopilot_executor import eligible,SOURCE_PATHS
class ExecutorTests(unittest.TestCase):
    def test_duplicate(self):
        sha="a"*40
        self.assertEqual(eligible(sha,[{"head_sha":sha}],SOURCE_PATHS,{sha},"ahead"),"already_dispatched")
    def test_unreviewed(self):
        sha="a"*40
        self.assertEqual(eligible(sha,[],SOURCE_PATHS,set(),"ahead"),"unreviewed_source")
    def test_unrelated(self):
        sha="a"*40
        self.assertEqual(eligible(sha,[],{"research/ai_agent/agent.py"},{sha},"ahead"),"no_relevant_source_change")
    def test_reviewed(self):
        sha="a"*40
        self.assertEqual(eligible(sha,[],{"research/dukascopy/backtest_v3.py"},{sha},"ahead"),"dispatch_training")
    def test_rewritten_history(self):
        sha="a"*40
        self.assertEqual(eligible(sha,[],SOURCE_PATHS,{sha},"diverged"),"invalid_compare")
