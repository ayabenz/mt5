"""Calendar acquisition test contracts; no live internet required."""
import json
import tempfile
import unittest
from pathlib import Path
from support_resistance_session_news import load_news,news_status
from import_tradingview_calendar import convert

class CalendarImportTests(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path=Path(self.dir.name)/"2024-07.json"
        self.start=__import__("datetime").date(2024,7,1)
        self.end=__import__("datetime").date(2024,8,1)
    def write(self,rows):
        self.path.write_text(json.dumps(rows))
    def test_high_impact_timezone_and_filtering(self):
        self.write([
            {"title":"CPI","date":"2024-07-11T12:30:00Z",
             "currency":"USD","impact":"High","id":123},
            {"title":"EUR decision","date":"2024-07-11T12:30:00Z",
             "currency":"EUR","impact":"High"},
        ])
        with self.assertRaisesRegex(ValueError,"Unexpected currency"):
            convert(self.path,self.start,self.end)
        self.write([{"title":"CPI","date":"2024-07-11T12:30:00Z",
                     "currency":"USD","impact":"High","id":123}])
        items,digest,n=convert(self.path,self.start,self.end)
        self.assertEqual(n,1)
        self.assertEqual(items[0]["timestamp_utc"],"2024-07-11T12:30:00Z")
    def test_reject_all_day_high(self):
        self.write([{"title":"FOMC tentative","date":"2024-07-11T12:30:00Z",
                     "currency":"USD","impact":"High","is_tentative":True}])
        with self.assertRaisesRegex(ValueError,"Untimed"):
            convert(self.path,self.start,self.end)
    def test_reject_empty_and_missing(self):
        self.write([])
        with self.assertRaisesRegex(ValueError,"Empty"):
            convert(self.path,self.start,self.end)
        self.write([{"title":"PCE","date":"2024-07-11T12:30:00Z",
                     "currency":"USD","impact":"High"}])
        self.assertEqual(len(convert(self.path,self.start,self.end)[0]),1)
    def test_calendar_news_boundary_correct(self):
        cal={"start":__import__("pandas").Timestamp("2024-07-01T00:00:00Z"),
             "end":__import__("pandas").Timestamp("2024-08-01T00:00:00Z"),
             "events":[__import__("pandas").Timestamp("2024-07-11T12:30:00Z")]}
        self.assertEqual(news_status("2024-07-11T12:00:00Z",cal),"blocked")
        self.assertEqual(news_status("2024-07-11T13:30:00Z",cal),"blocked")
        self.assertEqual(news_status("2024-07-01T00:40:00Z",cal),"unknown")
        self.assertEqual(news_status("2024-07-31T23:45:00Z",cal),"unknown")

if __name__=="__main__":
    unittest.main()
