import unittest
from scope_guard import validate_scope, agenda, safe_report
from log_signatures import classify_log
from unittest.mock import patch, MagicMock
import io

class GuardTests(unittest.TestCase):
    def test_repeat_config_rejected(self):
        d={"action":"report","run_id":None,"next_test":"Perform a safe configuration audit"}
        self.assertEqual(validate_scope(d,{"current_configuration":{"ready":True}}),(False,"completed_configuration_recheck"))
    def test_superseded_retry_rejected(self):
        d={"action":"retry_failed","run_id":1,"next_test":"retry"}
        self.assertFalse(validate_scope(d,{"failure_diagnostics":[{"run_id":1,"superseded":True}]})[0])
    def test_current_retry_allowed(self):
        d={"action":"retry_failed","run_id":1,"next_test":"retry"}
        self.assertTrue(validate_scope(d,{"failure_diagnostics":[{"run_id":1,"superseded":False}]})[0])
    def test_signatures_no_raw_text(self):
        raw=b"private-secret-value\nAssertionError: 'stop' != 'take'\nFileNotFoundError: output/training-four-arm-audit.json"
        result=classify_log(raw)
        self.assertIn("stop_take_mismatch",result["signatures"])
        self.assertIn("missing_training_audit",result["signatures"])
        self.assertNotIn("private-secret-value",str(result))
    def test_safe_fallback(self):
        self.assertEqual(safe_report({},"blocked")["action"],"report")

    def test_log_retrieval_command(self):
        from log_signatures import fetch_signatures
        commands=[]
        class FakeProcess:
            returncode=0
            def __init__(self, command, stdout, stderr):
                commands.append(command)
                stdout.write(b"AssertionError: 'stop' != 'take'")
            def wait(self,timeout=None): return 0
        with patch("log_signatures.subprocess.Popen",FakeProcess):
            result=fetch_signatures(12345)
        self.assertEqual(commands[0][:3],["gh","run","view"])
        self.assertIn("stop_take_mismatch",result["signatures"])
