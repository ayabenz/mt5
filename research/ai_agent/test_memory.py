import unittest
from memory import build_context, INPUT_BYTES, archive_index, retrieve, compact_model_evidence
import json

class ContextTests(unittest.TestCase):
    def test_history_compacted(self):
        records=[{"run_id":i,"decision":{"next_test":"x"*1500}} for i in range(30)]
        prompt, context=build_context({"runs":[]},records)
        self.assertEqual(context["journal_total"],30)
        self.assertGreaterEqual(context["journal_omitted"],22)
        self.assertEqual(context["recent_journal"][-1]["run_id"],29)
        self.assertLessEqual(len(prompt.encode())+len(json.dumps(context).encode()),INPUT_BYTES)
    def test_trade_risk_summary_survives_context_compaction(self):
        records=[{"run_id":i,"decision":{"next_test":"x"*1500}} for i in range(20)]
        evidence={"runs":[{"id":i,"workflow":"dukascopy-v3-training.yml"} for i in range(30)],
                  "performance_gate":{"strategy_approved":False,"arms":[{"arm":"baseline","blockers":["max_drawdown"]}]},
                  "trade_audit":{"status":"analyzed","training_only":True,
                      "arms":{"baseline":{"trades":53,"by_year":{"2023":{"trades":53}},
                          "halted_by_total_dd":True}}}}
        prompt,context=build_context(evidence,records)
        self.assertTrue(context["current_evidence"]["trade_audit"]["arms"]["baseline"]["halted_by_total_dd"])
        self.assertEqual(context["current_evidence"]["trade_audit"]["arms"]["baseline"]["by_year"]["2023"]["trades"],53)
        self.assertLessEqual(len(prompt.encode())+len(json.dumps(context).encode()),INPUT_BYTES)
        self.assertEqual(context["journal_total"],20)
    def test_required_context_fails_closed(self):
        with self.assertRaises(ValueError):
            build_context({"big":"x"*INPUT_BYTES},[])
    def test_scope_loaded(self):
        prompt, context=build_context({"runs":[]},[])
        self.assertIn("holdout",prompt)
        self.assertIn(context["tasks"]["active_task"], [t["id"] for t in context["tasks"]["tasks"] if t["status"]=="active"])

    def test_retrieval_preserves_relevant_old_decision(self):
        records=[{"run_id":i,"active_task":"other"} for i in range(20)]
        records[0].update(active_task="AI-002",decision={"next_test":"do not repeat"})
        chosen=retrieve(records,{"runs":[]},"AI-002")
        self.assertIn(0,[r["run_id"] for r in chosen])
        self.assertIn(19,[r["run_id"] for r in chosen])
    def test_archive_index_scans_old_records(self):
        records=[{"run_id":i,"outcomes":{"planner":"failure" if i==0 else "success"}} for i in range(20)]
        self.assertEqual(archive_index(records)["outcome_counts"]["planner:failure"],1)
