import unittest
from publish_study import checked
from autonomous_study import result_document
from test_autonomous_study import report

class PublisherValidationTests(unittest.TestCase):
    def test_valid(self):
        r=report();d=result_document(42,"yearly_robustness",r)
        import hashlib,json
        d["result_sha256"]=hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
        self.assertEqual(checked(d,r)["study_id"],d["study_id"])
    def test_tampered_result_rejected(self):
        import hashlib,json
        r=report();d=result_document(42,"realized_payoff",r)
        d["result_sha256"]=hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
        d["results"]["baseline"]["mean_realized_r"]=999
        with self.assertRaises(ValueError):checked(d,r)
    def test_holdout_leak_rejected(self):
        import hashlib,json
        r=report();d=result_document(42,"realized_payoff",r)
        d["result_sha256"]=hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
        d["holdout_evaluated"]=True
        with self.assertRaises(ValueError):checked(d,r)

if __name__=="__main__":unittest.main()
