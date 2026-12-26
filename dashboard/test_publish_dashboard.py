"""Regression tests for GitHub Contents >1 MiB dashboard snapshots."""
import base64
import json
import unittest
from unittest.mock import patch
from publish_dashboard import current_file

class LargeSnapshotTests(unittest.TestCase):
    def test_contents_api_encoding_none_uses_git_blob(self):
        raw=b'{"history":['+b'x'*1_100_000+b']}'
        sha="a"*64
        response={"type":"file","sha":sha,"encoding":"none","size":len(raw)}
        commands=[]
        def rest(args,**kwargs):
            commands.append(args)
            return type("Response",(),{"returncode":0,"stdout":json.dumps(response),"stderr":""})()
        def api(method,path,data=None):
            self.assertEqual(method,"GET")
            self.assertEqual(path,"repos/ayabenz/mt5/git/blobs/"+sha)
            return {"sha":sha,"encoding":"base64","content":base64.b64encode(raw).decode()}
        with patch("publish_dashboard.subprocess.run",side_effect=rest),patch("publish_dashboard.gh",side_effect=api):
            result_sha,data=current_file("dashboard/snapshot.json")
        self.assertEqual(result_sha,sha)
        self.assertEqual(data,raw)
    def test_regular_dashboard_uses_contents_payload(self):
        raw=b'# Dashboard\n'
        response={"type":"file","sha":"b"*64,"encoding":"base64",
                  "size":len(raw),"content":base64.b64encode(raw).decode()}
        with patch("publish_dashboard.subprocess.run",return_value=type("Response",(),{
            "returncode":0,"stdout":json.dumps(response),"stderr":""})()),patch("publish_dashboard.gh") as api:
            self.assertEqual(current_file("dashboard/README.md")[1],raw)
            api.assert_not_called()
    def test_tampered_blob_fails_closed(self):
        response={"type":"file","sha":"c"*64,"encoding":"none","size":1_200_000}
        with patch("publish_dashboard.subprocess.run",return_value=type("Response",(),{
            "returncode":0,"stdout":json.dumps(response),"stderr":""})()),patch("publish_dashboard.gh",return_value={
                "sha":"d"*64,"encoding":"base64","content":base64.b64encode(b'a'*1_200_000).decode()}):
            with self.assertRaises(ValueError):current_file("dashboard/snapshot.json")
if __name__=="__main__":unittest.main()
