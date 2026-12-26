"""Read-only research scorecard. Never promotes shadow or stress statistics.

Training eligibility is determined solely by the protected primary-risk gate.
The other fields are transparent exploratory warnings, not optimized signals.
"""
import math
from strategy_validation import training_gate

def number(value):
    if type(value) not in (int,float) or not math.isfinite(value):
        return None
    return float(value)

def scorecard(report):
    primary=report.get("candidate_result") or {}
    shadow=(report.get("low_risk_diagnostic") or {}).get("result") or {}
    shadow_diag=(report.get("low_risk_diagnostic") or {}).get("diagnosis") or {}
    stress=(report.get("execution_cost_stress") or {}).get("result") or {}
    annual=report.get("independent_training_years") or {}
    yearly={}
    for year in ("2023","2024","2025"):
        source=annual.get(year,{})
        yearly[year]={"trades":source.get("trades"),
                      "profit_factor":number(source.get("profit_factor")),
                      "halted_by_total_dd":source.get("halted_by_total_dd"),
                      "positive_net":number(source.get("net_closed_pnl_idr")) is not None
                            and source.get("net_closed_pnl_idr")>0}
    primary_ok=training_gate(primary)
    shadow_n=shadow.get("trades")
    sample_sufficient=type(shadow_n) is int and shadow_n>=300
    rvalue=number((shadow_diag.get("realized_r") or {}).get("mean"))
    stress_pf=number(stress.get("profit_factor"))
    primary_pf=number(primary.get("profit_factor"))
    return {
        "schema_version":1,"training_only":True,"holdout_evaluated":False,
        "independent_validation_evaluated":False,
        "eligible_for_independent_validation":primary_ok,
        "eligibility_source":"2pct_protected_primary_only",
        "primary":{"trades":primary.get("trades"),
                   "profit_factor":primary_pf,
                   "dd":number(primary.get("max_equity_drawdown_estimate")),
                   "halted_by_total_dd":primary.get("halted_by_total_dd")},
        "shadow_diagnostic_only":{"risk_pct":0.1,
                   "synthetic_fractional_lots":True,
                   "not_for_promotion":True,
                   "trades":shadow_n,
                   "sample_300_or_more":sample_sufficient,
                   "profit_factor":number(shadow.get("profit_factor")),
                   "mean_realized_r":rvalue},
        "execution_cost_stress":{"profit_factor":stress_pf,
              "fixed_cost_stress_only":True,
              "worse_pf_than_primary":(
                  stress_pf<primary_pf if stress_pf is not None and primary_pf is not None else None)},
        "independent_training_year_resets":yearly,
        "all_three_years_positive":all(yearly[y]["positive_net"] for y in yearly),
        "evidence_warnings":[
            "Shadow fractional lots and disabled DD stops are not executable.",
            "Yearly resets are within training, not independent OOS validation.",
            "Multiple training experiments create selection/overfitting risk."
        ]
    }
