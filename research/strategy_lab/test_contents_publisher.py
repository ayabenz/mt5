"""Regression: publish JSON through SHA-256-safe Contents API, never git trees."""
import base64
import json
import subprocess
import unittest
from unittest.mock import patch

from strategy_publish import publish_json,refresh_dashboard_after_publish

class ContentsApiRegression(unittest.TestCase):
    def test_publish_uses_contents_and_verifies_commit(self):
        calls=[]
        def fake_api(method,path,data=None):
            calls.append((method,path,data))
            return {"commit":{"sha":"a"*64}}
        with patch("strategy_publish.api",side_effect=fake_api):
            sha=publish_json("research/test/experiment.json",{"profit_factor":0.7},
                             "research(test): write guarded report")
        self.assertEqual(sha,"a"*64)
        self.assertEqual(len(calls),1)
        method,path,body=calls[0]
        self.assertEqual(method,"PUT")
        self.assertIn("/contents/research/test/experiment.json",path)
        self.assertNotIn("/git/trees",path)
        self.assertNotIn("/git/commits",path)
        self.assertEqual(body["branch"],"ea-ci")
        self.assertEqual(json.loads(base64.b64decode(body["content"])),
                         {"profit_factor":0.7})

    def test_dashboard_refresh_dispatches_main_workflow(self):
        calls=[]
        def fake_api(method,path,data=None):
            calls.append((method,path,data))
            return {}
        with patch("strategy_publish.api",side_effect=fake_api):
            self.assertTrue(refresh_dashboard_after_publish())
        self.assertEqual(calls,[("POST",
            "repos/ayabenz/mt5/actions/workflows/ai-agent-dashboard.yml/dispatches",
            {"ref":"main"})])

    def test_dashboard_outage_does_not_break_published_research(self):
        err=subprocess.CalledProcessError(1,["gh","api"])
        with patch("strategy_publish.api",side_effect=err):
            self.assertFalse(refresh_dashboard_after_publish())

    def test_invalid_commit_confirmation_fails_closed(self):
        with patch("strategy_publish.api",return_value={}):
            with self.assertRaises(ValueError):
                publish_json("research/test/experiment.json",{},"test")

    def test_github_api_failure_does_not_forge_success(self):
        error=subprocess.CalledProcessError(1,["gh","api"])
        with patch("strategy_publish.api",side_effect=error):
            with self.assertRaises(subprocess.CalledProcessError):
                publish_json("research/test/experiment.json",{},"test")

if __name__=="__main__":
    unittest.main()
