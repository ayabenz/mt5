import unittest
from unittest.mock import patch
import pandas as pd
from risk_censoring import RISKS,SIGNALS,run_matrix

class RiskCensorTests(unittest.TestCase):
    def test_frozen_comparison_scope(self):
        self.assertEqual(RISKS,(.005,.01,.02))
        self.assertEqual(len(SIGNALS),3)
        self.assertEqual(len(set(SIGNALS)),len(SIGNALS))
    def test_no_fractional_lot_or_disabled_risk_limits(self):
        idx=pd.date_range("2024-01-01",periods=5,freq="5min",tz="UTC")
        frame=pd.DataFrame(index=idx)
        signal=pd.DataFrame({"signal":[1,0,0,0,0],"segment":[0]*5,"atr14":[1.]*5},index=idx)
        candidate={"exit":{"sl_atr":2,"reward_risk":2.5}}
        call_args=[]
        def simulator(_,__,commission,slippage,**kwargs):
            call_args.append(kwargs)
            return dict(trades=1,eligible_signals=1,rejected={"minlot":0},
                        profit_factor=1.1,net_closed_pnl_idr=100.,
                        max_equity_drawdown_estimate=.01,halted_by_total_dd=False,
                        open_position_at_end=False)
        with patch("risk_censoring.variants",return_value={"A_buy_only":candidate}),patch(
            "risk_censoring.only_buy",return_value=candidate),patch(
            "risk_censoring.strategy_signals",return_value=signal),patch(
            "risk_censoring.delayed_cross_conjunction",return_value=signal),patch(
            "risk_censoring.simulate",side_effect=simulator):
            rows=run_matrix(frame,{})
        self.assertEqual(len(rows),9)
        self.assertEqual([r["risk_pct"] for r in rows[:3]],[.5,1.,2.])
        self.assertTrue(all(k["diagnostic_only"] is False for k in call_args))
        self.assertEqual([k["risk"] for k in call_args],list(RISKS)*3)
        self.assertTrue(all(r["drawdown_limits_enforced"] for r in rows))
        self.assertTrue(all(not r["synthetic_fractional_lots"] for r in rows))
        self.assertTrue(all(not r["strategy_approved"] for r in rows))
        self.assertEqual(sum(not r["counterfactual_nonproduction"] for r in rows),3)

if __name__=="__main__":unittest.main()
