import unittest
from diagnostics import summarize_jobs, collect_diagnostics

class DiagnosticsTests(unittest.TestCase):
    def test_no_raw_names(self):
        jobs=[{"id":1,"conclusion":"failure","steps":[{"number":1,"name":"Install private-secret-value","conclusion":"failure"}]}]
        result=summarize_jobs(jobs)
        self.assertEqual(result[0]["steps"][0]["category"],"dependency_setup")
        self.assertNotIn("private-secret-value",str(result))
    def test_superseded(self):
        runs=[{"id":1,"workflow":"a","conclusion":"failure"},{"id":2,"workflow":"a","conclusion":"success"}]
        result=collect_diagnostics(runs,lambda _:[])
        self.assertTrue(result[0]["superseded"])
    def test_success_not_diagnosed(self):
        self.assertEqual(collect_diagnostics([{"id":1,"workflow":"a","conclusion":"success"}],lambda _:self.fail()),[])
