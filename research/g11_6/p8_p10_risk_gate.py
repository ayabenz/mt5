"""P8/P10 hard gates for Japanese-indicator research, independent of V3 flags.

V3 'valid_for_ea_promotion' means scenario is a non-shadow executable-lot
simulation, NOT approval. This module deliberately ignores that misleading flag.
"""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class BrokerLotSpec:
    minimum: float
    step: float
    maximum: float
    tick_size: float
    tick_value_loss: float
    roundturn_commission_per_lot: float

def volume_from_risk(equity,entry,stop,side,spec,risk_pct=1.0):
    """Conservative diagnostic estimate, NOT a substitute for MQL5 OrderCalcProfit.

    Includes entry-to-SL tick distance and commission, never rounds lots upward.
    Returns 0 when broker minimum is not affordable.
    """
    if not isinstance(spec,BrokerLotSpec):
        raise TypeError("broker spec required")
    fields=(equity,entry,stop,risk_pct,spec.minimum,spec.step,spec.maximum,
            spec.tick_size,spec.tick_value_loss,spec.roundturn_commission_per_lot)
    if not all(math.isfinite(float(x)) for x in fields):
        raise ValueError("nonfinite volume input")
    if (equity<=0 or not 0<risk_pct<=1 or spec.minimum<=0 or spec.step<=0
        or spec.maximum<spec.minimum or spec.tick_size<=0
        or spec.tick_value_loss<=0 or spec.roundturn_commission_per_lot<0):
        raise ValueError("unsafe broker/risk spec")
    if side not in (1,-1) or (entry-stop)*side<=0:
        raise ValueError("SL must be against the position")
    ticks=math.ceil(abs(entry-stop)/spec.tick_size-1e-9)
    loss_per_lot=ticks*spec.tick_value_loss+spec.roundturn_commission_per_lot
    budget=equity*risk_pct/100
    if budget+1e-9 < spec.minimum*loss_per_lot:
        return 0.0
    steps=math.floor((min(spec.maximum,budget/loss_per_lot)-spec.minimum)/spec.step+1e-10)
    lot=round(spec.minimum+max(0,steps)*spec.step,8)
    if lot*loss_per_lot>budget+1e-6:
        return 0.0
    return lot

def promotion_gate(primary, *, tick_parity, mql_parity,
                   independent_validation, historical_news, broker_parity):
    """Never approve on training-only, fractional-lot, M5 proxy or compile-only evidence."""
    blockers=[]
    if not isinstance(primary,dict):
        return {"approved":False,"blockers":["missing_primary_result"]}
    if primary.get("diagnostic_only") is not False:
        blockers.append("diagnostic_or_missing_mode")
    if primary.get("drawdown_limits_enforced") is not True:
        blockers.append("risk_limits_not_enforced")
    # Simulator V3 uses daily_5pct, whereas project policy is max 3pct.
    # Requiring explicit evidence avoids accidentally promoting a 5pct backtest.
    if primary.get("daily_drawdown_limit_pct") != 3.0:
        blockers.append("daily_3pct_unverified")
    if type(primary.get("risk_per_trade_pct")) not in (int,float) or not 0 < primary["risk_per_trade_pct"] <= 1.0:
        blockers.append("per_trade_1pct_unverified")
    pf=primary.get("profit_factor")
    if type(pf) not in (int,float) or not math.isfinite(pf) or pf<1.5:
        blockers.append("profit_factor_below_1_5")
    if type(primary.get("trades")) is not int or primary["trades"]<300:
        blockers.append("insufficient_trades")
    dd=primary.get("max_equity_drawdown_estimate")
    if type(dd) not in (int,float) or not math.isfinite(dd) or dd>.10:
        blockers.append("drawdown_limit")
    if primary.get("halted_by_total_dd") is not False:
        blockers.append("total_drawdown_halt")
    if primary.get("open_position_at_end") is not False:
        blockers.append("unresolved_open_position")
    for label,ok in (("tick_parity",tick_parity),("mql_parity",mql_parity),
                     ("independent_validation",independent_validation),
                     ("historical_news",historical_news),("broker_parity",broker_parity)):
        if ok is not True:
            blockers.append(label+"_missing")
    return {"approved":not blockers,"blockers":blockers,
            "training_only_data_cannot_satisfy_independent_validation":True}
