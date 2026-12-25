import unittest
from research_focus import choose_focus

class FocusTests(unittest.TestCase):
    TASKS={"active_task":"AI-003"}
    def test_failure_takes_priority(self):
        ev={"failure_diagnostics":[{"run_id":7,"superseded":False}],
            "performance_gate":{"arms":[{"arm":"baseline"}],"strategy_approved":False}}
        self.assertEqual(choose_focus(ev,self.TASKS)["task_id"],"AI-003")
    def test_training_focus_when_ci_recovered(self):
        ev={"failure_diagnostics":[{"run_id":6,"superseded":True}],
            "performance_gate":{"arms":[{"arm":"baseline"}],"strategy_approved":False}}
        result=choose_focus(ev,self.TASKS)
        self.assertEqual(result["task_id"],"AI-004")
        self.assertEqual(result["phase"],"training_hypothesis")
    def test_training_coverage_preempts_parameter_search(self):
        ev={"trade_audit":{"status":"analyzed","training_only":True,
                "arms":{"baseline":{"trades":53,"by_year":{"2023":{"trades":53}}}}},
            "performance_gate":{"arms":[{"arm":"baseline"}],"strategy_approved":False}}
        focus=choose_focus(ev,self.TASKS)
        self.assertEqual(focus["task_id"],"AI-004")
        self.assertEqual(focus["phase"],"verify_training_coverage")
        self.assertIn("2024",focus["next_action"])
    def test_zero_trade_year_without_evidence_does_not_invent_cause(self):
        ev={"trade_audit":{"status":"analyzed","training_only":True,
                "arms":{"baseline":{"trades":0,"by_year":{}}}},
            "performance_gate":{"arms":[{"arm":"baseline"}],"strategy_approved":False}}
        self.assertEqual(choose_focus(ev,self.TASKS)["phase"],"training_hypothesis")
    def test_no_fabricated_evidence(self):
        ev={"performance_gate":{"arms":[]}}
        self.assertEqual(choose_focus(ev,self.TASKS)["phase"],"evidence_blocked")
    def test_does_not_mutate_registry(self):
        before=dict(self.TASKS)
        choose_focus({"performance_gate":{"arms":[{"arm":"baseline"}]}},self.TASKS)
        self.assertEqual(self.TASKS,before)
