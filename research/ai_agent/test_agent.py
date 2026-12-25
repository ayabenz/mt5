import json
import unittest
from agent import decide

class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.runs = [{"id":42,"workflow":"dukascopy-v3-training.yml","conclusion":"failure","attempt":1}]
        self.obj = {"action":"retry_failed","run_id":42,"diagnosis":"failure","hypothesis":"inspect","next_test":"retry"}
    def test_retry(self):
        self.assertEqual(decide(json.dumps(self.obj),self.runs)["run_id"],42)
    def test_unknown_run(self):
        self.obj["run_id"]=43
        with self.assertRaises(ValueError): decide(json.dumps(self.obj),self.runs)
    def test_no_shell(self):
        self.obj["command"]="echo test"
        with self.assertRaises(ValueError): decide(json.dumps(self.obj),self.runs)
    def test_no_repeat(self):
        self.runs[0]["attempt"]=2
        with self.assertRaises(ValueError): decide(json.dumps(self.obj),self.runs)
    def test_newer_run(self):
        self.runs.append(dict(self.runs[0],id=43,conclusion="success"))
        with self.assertRaises(ValueError): decide(json.dumps(self.obj),self.runs)
    def test_report(self):
        self.obj.update(action="report",run_id=None)
        self.assertEqual(decide(json.dumps(self.obj),self.runs)["action"],"report")

if __name__ == "__main__":
    unittest.main()
