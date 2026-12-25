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
    def test_rejects_higher_max_drawdown_and_preserves_limits(self):
        d={"action":"report","run_id":None,
           "diagnosis":"training halted",
           "hypothesis":"Temporary 15% max DD limit could allow 2024 trades",
           "next_test":"Run with 15% max DD"}
        self.assertEqual(validate_scope(d,{}),(False,"risk_limit_weakening"))
        d["hypothesis"]="Investigate stop/take chronology with unchanged protections"
        d["next_test"]="Independent training-year diagnostic with original 10% max DD"
        self.assertTrue(validate_scope(d,{})[0])
    def test_negative_expectancy_requires_all_frozen_periods(self):
        years={y:{"status":"independent_training_diagnostic","trades":10,
                  "profit_factor":.5,"net_closed_pnl_idr":-100} for y in ("2023","2024","2025")}
        arms={name:{"isolated_years":years} for name in
              ("baseline","relative_volume_ge_1p2","body_strength_ge_0p50","both_filters")}
        self.assertEqual(agenda({"trade_audit":{"status":"analyzed",
                         "training_only":True,"arms":arms}})["kind"],"diagnose_negative_expectancy")
    def test_confirmed_early_halt_agenda(self):
        ev={"trade_audit":{"status":"analyzed","training_only":True,
                "training_m1_bars_by_year":{"2024":355892},
                "arms":{"baseline":{"halted_by_total_dd":True,
                    "m5_signals_by_year":{"2024":3046}}}}}
        self.assertEqual(agenda(ev)["kind"],"analyze_early_risk_halt")
    def test_coverage_agenda_not_stuck_in_historical_failure(self):
        ev={"failure_diagnostics":[{"run_id":7,"superseded":True}],
            "trade_audit":{"status":"analyzed","training_only":True,
                "arms":{"baseline":{"trades":53,"by_year":{"2023":{"trades":53}}}}}}
        self.assertEqual(agenda(ev)["kind"],"verify_training_coverage")
    def test_rejects_manufactured_failure_on_training_focus(self):
        ev={"performance_gate":{"arms":[{"arm":"baseline"}],"strategy_approved":False}}
        d={"action":"report","run_id":None,"next_test":"Trigger a new failure for AI-003 validation"}
        self.assertEqual(validate_scope(d,ev),(False,"superseded_ci_or_pr_reproposal"))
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
