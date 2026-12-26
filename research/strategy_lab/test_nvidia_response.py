import unittest
from nvidia_response import parse_nvidia_choice
def response(content,reasoning=None):
    return {"choices":[{"message":{"role":"assistant","content":content,
                                    "reasoning_content":reasoning}}]}
class NVIDIAResponseTests(unittest.TestCase):
    C={"candidate":{"entry":"trend_retest"},"hypothesis":"Confirm trends","reason":"Test alternative"}
    def test_plain_json(self):
        import json
        self.assertEqual(parse_nvidia_choice(response(json.dumps(self.C)),"secret"),self.C)
    def test_markdown_fence(self):
        import json
        self.assertEqual(parse_nvidia_choice(response("```json\n"+json.dumps(self.C)+"\n```"),"secret"),self.C)
    def test_reasoning_prior_to_single_json(self):
        import json
        self.assertEqual(parse_nvidia_choice(response("Final hypothesis:\n"+json.dumps(self.C),"reasoning"),"secret"),self.C)
    def test_content_blocks(self):
        import json
        self.assertEqual(parse_nvidia_choice(response([{"type":"text","text":json.dumps(self.C)}]),"secret"),self.C)
    def test_never_accept_reasoning_only_or_tool_calls(self):
        import json
        with self.assertRaises(ValueError):
            parse_nvidia_choice(response(None,json.dumps(self.C)),"secret")
        bad=response(json.dumps(self.C));bad["choices"][0]["message"]["tool_calls"]=[{"type":"function"}]
        with self.assertRaises(ValueError):parse_nvidia_choice(bad,"secret")
    def test_reject_ambiguous_or_nonconforming_json(self):
        import json
        with self.assertRaises(ValueError):
            parse_nvidia_choice(response(json.dumps(self.C)+"\n"+json.dumps(self.C)),"secret")
        with self.assertRaises(ValueError):
            parse_nvidia_choice(response('{"code":"exec something"}'),"secret")
        with self.assertRaises(ValueError):
            parse_nvidia_choice(response(json.dumps(self.C)+" secret"),"secret")
if __name__=="__main__":unittest.main()
