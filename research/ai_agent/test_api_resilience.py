import datetime as dt
import unittest
from api_resilience import (safe_retry_after, classify_http, retry_wait,
  cooldown_until, active_cooldown, audit)

T=dt.datetime(2026,12,25,13,0,tzinfo=dt.timezone.utc)

class ApiResilienceTests(unittest.TestCase):
    def test_rate_limit_retry_after_seconds_and_date(self):
        self.assertEqual(safe_retry_after("120",T),120)
        self.assertEqual(safe_retry_after("Fri, 25 Dec 2026 13:05:00 GMT",T),300)
        self.assertIsNone(safe_retry_after("garbage",T))
        self.assertIsNone(safe_retry_after("nan",T))
    def test_retry_bounded(self):
        self.assertEqual(classify_http(429),"rate_limit")
        self.assertEqual(classify_http(503),"server")
        self.assertEqual(classify_http(401),"auth")
        self.assertIsNone(retry_wait("auth",1))
        self.assertIsNone(retry_wait("rate_limit",1,120))
        self.assertEqual(retry_wait("server",1),30)
        self.assertEqual(retry_wait("server",2),60)
        self.assertIsNone(retry_wait("server",3))
    def test_persistent_cooldown_survives_new_run_and_expires(self):
        failure=audit("unavailable","rate_limit",3,T,120)
        records=[{"api_health":failure}]
        self.assertIsNotNone(active_cooldown(records,T+dt.timedelta(minutes=2)))
        self.assertIsNone(active_cooldown(records,T+dt.timedelta(hours=1)))
        self.assertIsNone(active_cooldown(records+[{"api_health":audit("success",attempts=1)}],T))
    def test_no_secrets_in_audit(self):
        a=audit("unavailable","auth",1,T)
        self.assertEqual(set(a),{"status","category","attempts","secret_exposed","cooldown_until"})
        self.assertFalse(a["secret_exposed"])
        self.assertEqual(a["cooldown_until"],cooldown_until("auth",T))

if __name__=="__main__":
    unittest.main()
