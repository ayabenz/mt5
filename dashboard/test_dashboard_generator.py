import base64
import json
import unittest
from dashboard_generator import read_experiments,render,summarize,REQUIRED_RISK,read_history,render_history

def record(seq=1):
    return {"candidate_id":"aaaaaaaaaaaaaaaaaaaa","experiment_sequence":seq,
      "origin":"ai","candidate":{"entry":"trend_breakout","rsi_floor_buy":52,
      "rsi_ceiling_buy":70,"rsi_floor_sell":30,"rsi_ceiling_sell":48,
      "min_body":0,"min_relative_volume":1.2,"min_trend_atr":.1},
      "candidate_result":{"trades":11,"profit_factor":0.7,
      "net_closed_pnl_idr":-1000,"max_equity_drawdown_estimate":.11,
      "halted_by_total_dd":True},
      "training_only":True,"strategy_approved":False,"risk_policy":REQUIRED_RISK,
      "training_start":"2023-01-01","training_end_exclusive":"2025-05-01",
      "_path":"research/strategy_experiments_risk2_dailydd5/experiment_aaaaaaaaaaaaaaaaaaaa.json"}

def runs(status="completed",conclusion="success"):
    return [{"id":42,"status":status,"conclusion":conclusion,
      "created_at":"2026-12-25T10:00:00Z"}]

class DashboardTests(unittest.TestCase):
    def test_complete_budget_blocks_next(self):
        items=[record(i+1) for i in range(12)]
        state=summarize(items,runs(),[])
        self.assertIn("Audit expectancy",state["next"])
        self.assertFalse(state["strategy_approved"])
    def test_active_job_reflected(self):
        state=summarize([],runs("in_progress",None),
            [{"name":"train","status":"in_progress",
              "steps":[{"name":"Download training","status":"in_progress"}]}])
        self.assertIn("train",state["now"])
        self.assertIn("Download training",state["now"])
    def test_no_claim_of_profit(self):
        d=record()
        doc,_=render([d],runs(),[])
        self.assertIn("BELUM DISETUJUI",doc)
        self.assertIn("0.700",doc)
        self.assertIn("DD stop",doc)
    def test_reject_wrong_risk_and_bad_paths(self):
        d=record();d.pop("_path")
        name="experiment_aaaaaaaaaaaaaaaaaaaa.json"
        listing=[{"type":"file","name":name,"path":"research/strategy_experiments_risk2_dailydd5/"+name}]
        def fetch(path):
            if "/contents/research/strategy_experiments_risk2_dailydd5?" in path:return listing
            return {"encoding":"base64","content":base64.b64encode(json.dumps(d).encode()).decode()}
        self.assertEqual(len(read_experiments(fetch)),1)
        d["risk_policy"]={"risk_per_trade_pct":8}
        with self.assertRaises(ValueError):read_experiments(fetch)
    def test_escaping_untrusted_model_text(self):
        d=record();d["hypothesis"]="***<img src=x>***\\n| injected |"
        doc,_=render([d],runs(),[])
        self.assertNotIn("<img",doc)

class HistoryTests(unittest.TestCase):
    def test_pinned_reports_and_cache(self):
        rows=[]
        for g,count in ((1,12),(2,1)):
            for i in range(1,count+1):
                d=record(i)
                identity=f"{g*100+i:020x}"
                path=("research/strategy_experiments_risk2_dailydd5" if g==1 else
                      "research/strategy_campaigns/generation_002")+"/experiment_"+identity+".json"
                d.update(candidate_id=identity,generation=g,_path=path)
                rows.append((path,identity,d))
        calls=[]
        def fetch(path):
            if "/git/trees/" in path:
                return {"tree":[{"type":"blob","path":p,"sha":sha} for p,sha,_ in rows]}
            calls.append(path)
            d=next(d for _,sha,d in rows if path.endswith("/"+sha))
            return {"encoding":"base64","content":base64.b64encode(json.dumps(d).encode()).decode()}
        history=read_history(fetch)
        self.assertEqual(len(history),13)
        self.assertEqual(len(calls),13)
        calls.clear()
        self.assertEqual(read_history(fetch,history),history)
        self.assertEqual(calls,[])
        doc=render_history(history)
        self.assertIn("Generasi 1",doc)
        self.assertIn("Generasi 2",doc)
        self.assertIn("n/a",doc)
        self.assertIn("G2 #1",doc)
    def test_reject_truncated_history(self):
        with self.assertRaises(ValueError):
            read_history(lambda _: {"truncated":True})

if __name__=="__main__":unittest.main()
