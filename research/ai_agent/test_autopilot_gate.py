import unittest
from autopilot_gate import signature,should_run,should_retry_pending

class AutopilotGateTests(unittest.TestCase):
    def test_pending_study_recovery_is_bounded(self):
        sig="x"*64
        self.assertTrue(should_retry_pending(sig,[],["study1"]))
        self.assertFalse(should_retry_pending(sig,[],[]))
        self.assertFalse(should_retry_pending(sig,[{"upstream_signature":sig}]*8,["study1"]))
        self.assertTrue(should_retry_pending(sig,[{"upstream_signature":"other"}]*50,["study1"]))

    def test_new_evidence(self):
        sig=signature({"a":1},"a"*64)
        self.assertTrue(should_run(sig,[]))
    def test_identical_evidence_skipped_after_success(self):
        sig=signature({"a":1},"a"*64)
        self.assertFalse(should_run(sig,[{"upstream_signature":sig,"outcomes":{"planner":"success"}}]))
    def test_identical_evidence_skipped_after_failure(self):
        sig=signature({"a":1},"a"*64)
        self.assertFalse(should_run(sig,[{"upstream_signature":sig,"outcomes":{"planner":"failure"}}]))
    def test_new_workflow_run_restarts(self):
        old=signature({"a":1},"a"*64)
        new=signature({"a":2},"a"*64)
        self.assertTrue(should_run(new,[{"upstream_signature":old}]))
    def test_new_approved_sha_restarts(self):
        old=signature({"a":1},"a"*64)
        new=signature({"a":1},"b"*64)
        self.assertNotEqual(old,new)
