"""Mocked publisher: no trusted code execution and no writes to main or ea-ci."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from publish_proposal import publish,stage_patch
from patch_proposal import TARGETS

TARGET=TARGETS["dukascopy-v3-training.yml"]

class PublisherTests(unittest.TestCase):
    def test_stages_valid_python_without_execution(self):
        diff="--- a/"+TARGET+"\n+++ b/"+TARGET+"\n@@ -1 +1 @@\n-old\n+new\n"
        self.assertEqual(stage_patch("old\n",TARGET,diff),"new\n")
    def test_rejects_new_sensitive_import(self):
        diff="--- a/"+TARGET+"\n+++ b/"+TARGET+"\n@@ -1 +1,2 @@\n old\n+import os\n"
        with self.assertRaises(ValueError):
            stage_patch("old\n",TARGET,diff)
    def test_draft_commit_only_two_allowlisted_paths(self):
        proposal={"action":"propose_patch","target_file":TARGET,
            "unified_diff":"--- a/"+TARGET+"\n+++ b/"+TARGET+"\n@@ -1 +1 @@\n-old\n+new\n",
            "diagnosis":"A reproducible failure","test_plan":"Test regression locally"}
        calls=[]
        def fake_gh(method,endpoint,payload):
            calls.append((method,endpoint,payload))
            if endpoint.endswith("/git/trees"): return {"sha":"b"*64}
            if endpoint.endswith("/git/commits"): return {"sha":"c"*64}
            if endpoint.endswith("/pulls"): return {"html_url":"https://github.com/example/pr/1"}
            return {}
        def fake_get(endpoint):
            if endpoint.endswith("ref/heads/ea-ci"): return {"object":{"sha":"a"*64}}
            return {"tree":{"sha":"d"*64}}
        with tempfile.TemporaryDirectory() as tmp:
            prev=os.getcwd()
            try:
                os.chdir(tmp)
                Path("proposal").mkdir()
                Path("proposal/patch-proposal.json").write_text(json.dumps(proposal))
                p=Path(TARGET);p.parent.mkdir(parents=True);p.write_text("old\n")
                with patch.dict(os.environ,{"GITHUB_RUN_ID":"123","GITHUB_SHA":"a"*64}):
                    with patch("publish_proposal.gh",side_effect=fake_gh):
                        with patch("publish_proposal.gh_get",side_effect=fake_get):
                            publish()
            finally:
                os.chdir(prev)
        self.assertEqual(len(calls),4)
        self.assertEqual(calls[0][1],"repos/ayabenz/mt5/git/trees")
        paths={e["path"] for e in calls[0][2]["tree"]}
        self.assertEqual(paths,{TARGET,"docs/ai-proposals/123.md"})
        self.assertTrue(calls[-1][2]["draft"])
        self.assertEqual(calls[-1][2]["base"],"ea-ci")
    def test_no_change_creates_no_branch(self):
        obj={"action":"no_change","target_file":None,"unified_diff":None,
             "diagnosis":"No current failed workflow","test_plan":"Wait for new failure"}
        with tempfile.TemporaryDirectory() as tmp:
            prev=os.getcwd()
            try:
                os.chdir(tmp)
                Path("proposal").mkdir()
                Path("proposal/patch-proposal.json").write_text(json.dumps(obj))
                with patch.dict(os.environ,{"GITHUB_RUN_ID":"123","GITHUB_SHA":"a"*64}):
                    with patch("publish_proposal.gh",side_effect=AssertionError("unexpected write")):
                        publish()
            finally:
                os.chdir(prev)
