import unittest
from config_check import classify
URL="https://api.example.com/v1"
MODEL="quotum-test"

class ConfigurationTests(unittest.TestCase):
    def test_missing(self):
        self.assertEqual(classify("","secret",URL,MODEL)["activation"],"missing")
        self.assertFalse(classify("","secret")["ready"])
    def test_disabled(self):
        self.assertFalse(classify("false","secret",URL,MODEL)["ready"])
    def test_enabled(self):
        self.assertTrue(classify(" TRUE ","secret",URL,MODEL)["ready"])
    def test_missing_key(self):
        self.assertFalse(classify("true","",URL,MODEL)["ready"])
    def test_missing_endpoint_or_model_disables_api(self):
        self.assertFalse(classify("true","secret","",MODEL)["ready"])
        self.assertFalse(classify("true","secret",URL,"")["ready"])
    def test_invalid(self):
        self.assertEqual(classify("yes","secret",URL,MODEL)["activation"],"invalid")
