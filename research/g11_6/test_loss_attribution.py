import unittest
from loss_attribution import diagnosis,group_summary

class AttributionTests(unittest.TestCase):
    def sample(self,pnl,year,direction,reason,hour,entry_bar=False):
        return {"entry":f"{year}-04-15T10:00:00+00:00",
            "exit":f"{year}-04-15T10:05:00+00:00",
            "pnl_idr":pnl,"direction":direction,"reason":reason,
            "entry_hour_utc":hour,"exit_on_entry_bar":entry_bar,
            "realized_r_multiple":pnl/100}
    def test_trade_ledger_groups_are_descriptive(self):
        trades=[self.sample(100,2023,1,"take",10),
                self.sample(-50,2024,-1,"stop",12,True),
                self.sample(-25,2024,1,"stop",10)]
        result=diagnosis(trades)
        self.assertEqual(result["all"]["trades"],3)
        self.assertAlmostEqual(result["all"]["profit_factor"],100/75)
        self.assertEqual(result["all"]["stop_exits"],2)
        self.assertEqual(result["all"]["entry_bar_exits"],1)
        self.assertEqual(result["by_entry_year"]["2024"]["trades"],2)
        self.assertEqual(result["by_direction"]["BUY"]["trades"],2)
        self.assertEqual(result["by_utc_hour"]["10"]["trades"],2)
        self.assertTrue(result["posthoc_filtering_prohibited"])
    def test_empty_ledger(self):
        self.assertEqual(diagnosis([])["all"]["trades"],0)
        self.assertEqual(group_summary([],lambda _:0),{})
    def test_no_loss_pf_is_undefined(self):
        out=group_summary([self.sample(100,2023,1,"take",10)],lambda _:"x")
        self.assertIsNone(out["x"]["profit_factor"])

if __name__=="__main__":unittest.main()
