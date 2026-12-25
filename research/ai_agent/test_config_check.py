import unittest
from config_check import classify

class ConfigurationTests(unittest.TestCase):
    def test_missing(self):
        self.assertEqual(classify("","secret")["activation"],"missing")
        self.assertFalse(classify("","secret")["ready"])
    def test_disabled(self):
        self.assertFalse(classify("false","secret")["ready"])
    def test_enabled(self):
        self.assertTrue(classify(" TRUE ","secret")["ready"])
    def test_missing_key(self):
        self.assertFalse(classify("true","")["ready"])
    def test_invalid(self):
        self.assertEqual(classify("yes","secret")["activation"],"invalid")
