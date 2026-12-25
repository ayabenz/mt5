import unittest
from autonomous_study import choose,stable_id,summarize,result_document,CATALOG

def report():
    trade=lambda v,r:{"pnl_idr":v,"realized_r_multiple":r,"reason":"take" if v>0 else "stop","lot":.01}
    arm={"trades":2,"trade_ledger":[trade(10,1.5),trade(-20,-1.)],
         "net_closed_pnl_idr":-10,
         "isolated_years":{y:{"status":"independent_training_diagnostic",
                "trades":2,"net_closed_pnl_idr":-10,"profit_factor":.5,
                "max_equity_drawdown_estimate":.01,"halted_by_total_dd":False,
                "mean_realized_r_multiple":.25} for y in ("2023","2024","2025")}}
    return {"training_only_no_validation_evaluated":True,"holdout_untouched":True,
            "training_start":"2023-01-01","training_end_exclusive":"2025-05-01",
            "cost_scenario":{"fixed_usdidr":18000},
            "arms":{x:arm for x in ("baseline","relative_volume_ge_1p2","body_strength_ge_0p50","both_filters")}}

class StudyTests(unittest.TestCase):
    def test_model_can_choose_only_catalog(self):
        self.assertEqual(choose(42,set(),{"next_test":"Investigate commission and spread"}),"execution_cost_stress")
        self.assertEqual(choose(42,set(),{"next_test":"please write new trading code"}),CATALOG[0])
    def test_dedup_and_next_step(self):
        first=stable_id(42,"realized_payoff")
        self.assertEqual(choose(42,{first},{"next_test":"realized payoff"}),"yearly_robustness")
        self.assertIsNone(choose(42,{stable_id(42,x) for x in CATALOG},{}))
    def test_boundary_rejected(self):
        x=report();x["holdout_untouched"]=False
        with self.assertRaises(ValueError): summarize(x,"realized_payoff")
    def test_negative_expectancy_and_no_promotion(self):
        x=result_document(42,"realized_payoff",report())
        self.assertAlmostEqual(x["results"]["baseline"]["win_rate_gap"],-.16666667)
        self.assertFalse(x["strategy_approved"])
    def test_adverse_cost_only(self):
        x=summarize(report(),"execution_cost_stress")["baseline"]
        self.assertLess(x["cost_stressed_net_pnl_idr"],x["observed_net_pnl_idr"])
    def test_no_model_generated_code(self):
        with self.assertRaises(ValueError): summarize(report(),"change_EA_risk")

if __name__=="__main__":unittest.main()
