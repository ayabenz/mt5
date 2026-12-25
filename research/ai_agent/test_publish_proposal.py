"""Mocked direct publisher: commits only independently validated research source to ea-ci."""
import json
import hashlib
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
    def test_direct_commit_exactly_one_allowlisted_path(self):
        proposal={"action":"propose_patch","target_file":TARGET,
            "unified_diff":"--- a/"+TARGET+"\n+++ b/"+TARGET+"\n@@ -1 +1 @@\n-old\n+new\n",
            "diagnosis":"A reproducible failure","test_plan":"Test regression locally"}
        calls=[]
        def fake_gh(method,endpoint,payload):
            calls.append((method,endpoint,payload))
            if endpoint.endswith("/git/trees"): return {"sha":"b"*64}
            if endpoint.endswith("/git/commits"): return {"sha":"c"*64}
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
                Path("validation").mkdir()
                Path("validation/validated-source-sha256.txt").write_text(hashlib.sha256(b"new\n").hexdigest())
                p=Path(TARGET);p.parent.mkdir(parents=True);p.write_text("old\n")
                with patch.dict(os.environ,{"GITHUB_RUN_ID":"123","GITHUB_SHA":"a"*64,"APPROVED_SOURCE_SHA":"a"*64}):
                    with patch("publish_proposal.gh",side_effect=fake_gh):
                        with patch("publish_proposal.gh_get",side_effect=fake_get):
                            publish()
            finally:
                os.chdir(prev)
        self.assertEqual(len(calls),3)
        self.assertEqual(calls[0][1],"repos/ayabenz/mt5/git/trees")
        paths={e["path"] for e in calls[0][2]["tree"]}
        self.assertEqual(paths,{TARGET})
        self.assertEqual(calls[-1][0],"PATCH")
        self.assertEqual(calls[-1][1],"repos/ayabenz/mt5/git/refs/heads/ea-ci")
        self.assertFalse(calls[-1][2]["force"])
    def test_rejects_stale_validation_digest(self):
        proposal={"action":"propose_patch","target_file":TARGET,
            "unified_diff":"--- a/"+TARGET+"\n+++ b/"+TARGET+"\n@@ -1 +1 @@\n-old\n+new\n",
            "diagnosis":"A reproducible failure","test_plan":"Test regression locally"}
        with tempfile.TemporaryDirectory() as tmp:
            previous=os.getcwd()
            try:
                os.chdir(tmp)
                Path("proposal").mkdir()
                Path("proposal/patch-proposal.json").write_text(json.dumps(proposal))
                Path("validation").mkdir()
                Path("validation/validated-source-sha256.txt").write_text("0"*64)
                t=Path(TARGET);t.parent.mkdir(parents=True);t.write_text("old\n")
                with patch.dict(os.environ,{"GITHUB_RUN_ID":"123","GITHUB_SHA":"a"*64,"APPROVED_SOURCE_SHA":"a"*64}):
                    with patch("publish_proposal.gh",side_effect=AssertionError("unexpected write")):
                        with self.assertRaises(ValueError):
                            publish()
            finally:
                os.chdir(previous)

    def test_no_change_creates_no_commit(self):
        obj={"action":"no_change","target_file":None,"unified_diff":None,
             "diagnosis":"No current failed workflow","test_plan":"Wait for new failure"}
        with tempfile.TemporaryDirectory() as tmp:
            prev=os.getcwd()
            try:
                os.chdir(tmp)
                Path("proposal").mkdir()
                Path("proposal/patch-proposal.json").write_text(json.dumps(obj))
                with patch.dict(os.environ,{"GITHUB_RUN_ID":"123","GITHUB_SHA":"a"*64,"APPROVED_SOURCE_SHA":"a"*64}):
                    with patch("publish_proposal.gh",side_effect=AssertionError("unexpected write")):
                        publish()
            finally:
                os.chdir(prev)
