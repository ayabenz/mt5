"""Mocked publisher contract: proposal never applies model code."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from publish_proposal import publish
from patch_proposal import TARGETS

class PublisherTests(unittest.TestCase):
    def test_only_draft_review_doc_and_no_source_modification(self):
        target=TARGETS["dukascopy-v3-training.yml"]
        proposal={"action":"propose_patch","target_file":target,
                  "unified_diff":"--- a/"+target+"\n+++ b/"+target+"\n@@ -1 +1 @@\n-old\n+new\n",
                  "diagnosis":"A reproducible failure","test_plan":"Test regression locally"}
        calls=[]
        def fake_gh(method, endpoint, payload):
            calls.append((method,endpoint,payload))
            return {"html_url":"https://github.com/example/draft/1"} if endpoint.endswith("/pulls") else {}
        with tempfile.TemporaryDirectory() as tmp:
            previous=os.getcwd()
            try:
                os.chdir(tmp)
                Path("proposal").mkdir()
                Path("proposal/patch-proposal.json").write_text(json.dumps(proposal))
                with patch.dict(os.environ,{"GITHUB_RUN_ID":"123","GITHUB_SHA":"a"*64}):
                    with patch("publish_proposal.gh",side_effect=fake_gh):
                        publish()
            finally:
                os.chdir(previous)
        self.assertEqual(len(calls),3)
        self.assertEqual(calls[0][1],"repos/ayabenz/mt5/git/refs")
        self.assertEqual(calls[1][1],"repos/ayabenz/mt5/contents/docs/ai-proposals/123.md")
        self.assertTrue(calls[2][2]["draft"])
        self.assertEqual(calls[2][2]["base"],"ea-ci")
        self.assertFalse(any("/contents/research/" in endpoint for _,endpoint,_ in calls))
    def test_no_change_creates_no_branch(self):
        obj={"action":"no_change","target_file":None,"unified_diff":None,
             "diagnosis":"No current failed workflow","test_plan":"Wait for new failure"}
        with tempfile.TemporaryDirectory() as tmp:
            previous=os.getcwd()
            try:
                os.chdir(tmp)
                Path("proposal").mkdir()
                Path("proposal/patch-proposal.json").write_text(json.dumps(obj))
                with patch.dict(os.environ,{"GITHUB_RUN_ID":"123","GITHUB_SHA":"a"*64}):
                    with patch("publish_proposal.gh",side_effect=AssertionError("unexpected write")):
                        publish()
            finally:
                os.chdir(previous)
