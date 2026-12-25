import unittest
from datetime import datetime,timezone
from resume_research import status
from research_manager import REQUIRED_RISK
def rows(g):
    return [{"experiment_sequence":i+1,"candidate_id":f"{g:03d}{i:03d}",
             "training_only":True,"strategy_approved":False,"risk_policy":REQUIRED_RISK,
             "campaign_started_at_utc":("2026-12-25T02:00:00+00:00" if i==0 else None),
             "candidate_result":{"profit_factor":0.7,"trades":20,
                "net_closed_pnl_idr":-1000,"max_equity_drawdown_estimate":.11,
                "halted_by_total_dd":True}} for i in range(12)]
T=datetime(2026,12,25,12,tzinfo=timezone.utc)
class ResumeTests(unittest.TestCase):
    def test_legacy_exhausted_starts_second_generation(self):
        d=status({},[{"status":"completed","conclusion":"success"}],{1:rows(1)},T)
        self.assertEqual(d["action"],"dispatch_next_generation")
    def test_next_generation_same_day_after_audit(self):
        d=status({},[{"status":"completed","conclusion":"success"}],{1:rows(1),2:list(reversed(rows(2)))},T)
        self.assertEqual(d["action"],"dispatch_next_generation")
        self.assertEqual(d["generation"],3)
    def test_next_utc_day_resumes(self):
        now=datetime(2026,12,26,2,tzinfo=timezone.utc)
        d=status({},[{"status":"completed","conclusion":"success"}],{1:rows(1),2:rows(2)},now)
        self.assertEqual(d["generation"],3)
    def test_active_and_failed_runs_block(self):
        self.assertEqual(status({},[{"status":"in_progress"}],{1:rows(1)},T)["action"],"active")
        self.assertEqual(status({},[{"status":"completed","conclusion":"failure"}],{1:rows(1)},T)["action"],"blocked_failure")
    def test_incomplete_campaign_never_starts_other(self):
        self.assertEqual(status({},[{"status":"completed","conclusion":"success"}],
             {1:rows(1),2:rows(2)[:3]},T)["action"],"incomplete_campaign")
if __name__=="__main__":unittest.main()
