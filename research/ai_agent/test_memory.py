import unittest
from memory import build_context, INPUT_BYTES
import json

class ContextTests(unittest.TestCase):
    def test_history_compacted(self):
        records=[{"run_id":i,"decision":{"next_test":"x"*1500}} for i in range(30)]
        prompt, context=build_context({"runs":[]},records)
        self.assertEqual(context["journal_total"],30)
        self.assertGreaterEqual(context["journal_omitted"],22)
        self.assertEqual(context["recent_journal"][-1]["run_id"],29)
        self.assertLessEqual(len(prompt.encode())+len(json.dumps(context).encode()),INPUT_BYTES)
    def test_required_context_fails_closed(self):
        with self.assertRaises(ValueError):
            build_context({"big":"x"*INPUT_BYTES},[])
    def test_scope_loaded(self):
        prompt, context=build_context({"runs":[]},[])
        self.assertIn("holdout",prompt)
        self.assertEqual(context["tasks"]["active_task"],"AI-002")
