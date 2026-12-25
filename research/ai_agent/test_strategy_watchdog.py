import unittest
from strategy_watchdog import classify

def run(status="completed",conclusion="failure",attempt=1):
    return {"id":123,"status":status,"conclusion":conclusion,"run_attempt":attempt,
            "head_branch":"ea-ci","event":"workflow_dispatch"}

def jobs(step="Dependencies"):
    return [{"conclusion":"failure","steps":[{"name":step,"conclusion":"failure"}]}]

class WatchdogTests(unittest.TestCase):
    def test_one_transient_failure_retry(self):
        self.assertEqual(classify([run()],jobs(),3),("retry_transient_once",123))
    def test_never_retry_backtest_failure(self):
        self.assertEqual(classify([run()],jobs("Run one guarded hypothesis against fixed baseline"),3)[0],"nontransient_or_unknown_failure")
    def test_never_retry_validation_or_publish(self):
        self.assertEqual(classify([run()],jobs("Independently verify and commit JSON-only training research"),3)[1],None)
    def test_never_duplicate_active_run(self):
        self.assertEqual(classify([run("in_progress",None)],[],3)[0],"active_run")
    def test_rerun_only_once(self):
        self.assertEqual(classify([run(attempt=2)],jobs(),3)[0],"retry_exhausted")
    def test_stop_when_budget_exhausted(self):
        self.assertEqual(classify([run()],jobs(),12)[0],"completed_budget")
    def test_no_auto_restart_without_failure(self):
        self.assertEqual(classify([run(conclusion="success")],[],3)[0],"not_failed")
    def test_branch_mismatch(self):
        x=run();x["head_branch"]="main"
        self.assertEqual(classify([x],jobs(),3)[0],"unsafe_source")

if __name__=="__main__":
    unittest.main()
