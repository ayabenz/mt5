import unittest
from patch_proposal import validate, plan, TARGETS

class PatchTests(unittest.TestCase):
    def test_no_current_failure(self):
        self.assertEqual(plan({"failure_diagnostics":[{"run_id":1,"workflow":"dukascopy-v3-training.yml","superseded":True}]}),[])
    def test_current_failure(self):
        self.assertEqual(plan({"failure_diagnostics":[{"run_id":1,"workflow":"dukascopy-v3-training.yml","superseded":False}]})[0]["run_id"],1)
    def test_valid_diff(self):
        path=TARGETS["dukascopy-v3-training.yml"]
        obj={"action":"propose_patch","target_file":path,
             "unified_diff":"--- a/"+path+"\n+++ b/"+path+"\n@@ -1 +1 @@\n-old\n+new\n",
             "diagnosis":"A reproducible failure","test_plan":"Test regression locally"}
        self.assertEqual(validate(obj,{path})["action"],"propose_patch")
    def test_reject_other_paths(self):
        path="src/EA.mq5"
        obj={"action":"propose_patch","target_file":path,
             "unified_diff":"--- a/"+path+"\n+++ b/"+path+"\n@@ -1 +1 @@\n-old\n+new\n",
             "diagnosis":"A reproducible failure","test_plan":"Test regression locally"}
        with self.assertRaises(ValueError):validate(obj,set(TARGETS.values()))
    def test_no_change_must_be_null(self):
        with self.assertRaises(ValueError):validate(
            {"action":"no_change","target_file":"any","unified_diff":None,
             "diagnosis":"No issue reported","test_plan":"Wait for evidence"},set())
