"""Regression checks for DST-correct session gates and conservative news handling."""
import json
import tempfile
import unittest
from pathlib import Path
from support_resistance_session_news import sessions_at,load_news,news_status,stats,summarize

class SessionNewsContracts(unittest.TestCase):
    def test_tokyo_session(self):
        self.assertIn("Asia",sessions_at("2024-01-02T01:00:00Z"))
        self.assertNotIn("Asia",sessions_at("2024-01-02T10:00:00Z"))
    def test_london_dst(self):
        self.assertIn("Europe",sessions_at("2024-01-15T08:00:00Z"))
        self.assertNotIn("Europe",sessions_at("2024-01-15T07:00:00Z"))
        self.assertIn("Europe",sessions_at("2024-07-15T07:00:00Z"))
        self.assertNotIn("Europe",sessions_at("2024-07-15T06:00:00Z"))
    def test_new_york_dst(self):
        self.assertIn("America",sessions_at("2024-01-15T13:00:00Z"))
        self.assertNotIn("America",sessions_at("2024-01-15T12:00:00Z"))
        self.assertIn("America",sessions_at("2024-07-15T12:00:00Z"))
        self.assertNotIn("America",sessions_at("2024-07-15T11:00:00Z"))
    def test_multiple_sessions_allowed(self):
        x=sessions_at("2024-07-15T12:30:00Z")
        self.assertIn("Europe",x)
        self.assertIn("America",x)
    def test_weekends_excluded(self):
        self.assertEqual(sessions_at("2024-07-13T13:00:00Z"),[])
    def test_news_missing_is_unknown_not_clear(self):
        self.assertEqual(news_status("2024-07-15T13:00:00Z",None),"unknown")
    def calendar(self,events):
        obj={"source":"Example independent historical calendar source",
             "coverage_certified":True,
             "coverage_start_utc":"2024-01-01T00:00:00Z",
             "coverage_end_utc":"2025-01-01T00:00:00Z",
             "events":events}
        temp=tempfile.TemporaryDirectory()
        path=Path(temp.name)/"news.json"
        path.write_text(json.dumps(obj))
        self.addCleanup(temp.cleanup)
        return load_news(path)
    def test_usd_high_impact_buffer(self):
        cal=self.calendar([{"timestamp_utc":"2024-07-15T13:30:00Z",
            "currency":"USD","impact":"HIGH","title":"Example event"}])
        self.assertEqual(news_status("2024-07-15T13:00:00Z",cal),"blocked")
        self.assertEqual(news_status("2024-07-15T14:30:00Z",cal),"blocked")
        self.assertEqual(news_status("2024-07-15T14:31:00Z",cal),"clear")
    def test_non_usd_and_lower_impact_not_blocked(self):
        cal=self.calendar([
            {"timestamp_utc":"2024-07-15T13:30:00Z","currency":"EUR",
             "impact":"HIGH","title":"Example"},
            {"timestamp_utc":"2024-07-15T13:30:00Z","currency":"USD",
             "impact":"LOW","title":"Example"}])
        self.assertEqual(news_status("2024-07-15T13:15:00Z",cal),"clear")
    def test_calendar_edges_unknown(self):
        cal=self.calendar([])
        self.assertEqual(news_status("2024-01-01T00:05:00Z",cal),"unknown")
        self.assertEqual(news_status("2024-12-31T23:45:00Z",cal),"unknown")
    def test_unverified_calendar_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"invalid.json"
            p.write_text(json.dumps({"source":"Example independent historical calendar",
                "coverage_certified":False,"events":[],
                "coverage_start_utc":"2024-01-01T00:00:00Z",
                "coverage_end_utc":"2025-01-01T00:00:00Z"}))
            with self.assertRaises(ValueError):
                load_news(p)
    def test_partition_and_overlap(self):
        rows=[
            {"sessions":["Europe","America"],"session_eligible":True,
             "news_status":"unknown","news_clear_and_session_eligible":False,
             "first_passage":"favorable_first"},
            {"sessions":[],"session_eligible":False,"news_status":"unknown",
             "news_clear_and_session_eligible":False,"first_passage":None}]
        result=summarize(rows)
        self.assertEqual(result["session_any"]["events"],1)
        self.assertEqual(result["session_Europe"]["events"],1)
        self.assertEqual(result["session_America"]["events"],1)
        self.assertEqual(result["news_clear_session"]["events"],0)
        self.assertEqual(result["news_unknown_session"]["events"],1)

if __name__=="__main__":
    unittest.main()
