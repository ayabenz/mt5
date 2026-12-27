"""P15/P16 conservative, causal tick execution simulator.

Diagnostic research only. XAUUSD contract/tick-value parameters are explicit,
NOT assumed to match an MT5 broker. Entry occurs on the NEXT observed tick
after a Renko reversal; actual bid/ask sides and stop-first single tick apply.
No future candle OHLC, no martingale, no naked orders, no margin assumptions.
Fail closed on missing historical news (technical_only_no_news must be explicit).
"""
from dataclasses import dataclass
import math
import pandas as pd
from research.g11_6.p7_tick_engine import TickRenko
from research.g11_6.p8_p10_risk_gate import BrokerLotSpec,volume_from_risk

@dataclass(frozen=True)
class ExecutionConfig:
    starting_equity:float=6_000_000.
    fx_idr_per_usd:float=18_000.
    contract_oz:float=100.
    volume_min:float=.01
    volume_step:float=.01
    volume_max:float=100.
    tick_size:float=.01
    max_spread_price:float=.50
    entry_slippage_price:float=.05
    exit_slippage_price:float=.05
    commission_per_lot_side_usd:float=3.5
    brick_price:float=2.
    stop_bricks:float=2.
    reward_risk:float=1.5
    risk_per_trade_pct:float=1.
    daily_dd_pct:float=3.
    total_dd_pct:float=10.
    session_start_utc:int=8
    session_end_utc:int=21
    technical_only_no_news:bool=False

    def validate(self):
        values=[self.starting_equity,self.fx_idr_per_usd,self.contract_oz,
                self.volume_min,self.volume_step,self.volume_max,self.tick_size,
                self.max_spread_price,self.entry_slippage_price,self.exit_slippage_price,
                self.commission_per_lot_side_usd,self.brick_price,self.stop_bricks,
                self.reward_risk,self.risk_per_trade_pct,self.daily_dd_pct,self.total_dd_pct]
        if not all(math.isfinite(x) for x in values):
            raise ValueError("nonfinite execution parameter")
        if not (self.starting_equity>0 and self.fx_idr_per_usd>0 and self.contract_oz>0
                and 0<self.volume_min<=self.volume_max and self.volume_step>0
                and self.tick_size>0 and self.max_spread_price>0
                and self.entry_slippage_price>=0 and self.exit_slippage_price>=0
                and self.commission_per_lot_side_usd>=0 and self.brick_price>0
                and self.stop_bricks>0 and self.reward_risk>0
                and 0<self.risk_per_trade_pct<=1
                and 0<self.daily_dd_pct<=3 and 0<self.total_dd_pct<=10
                and 0<=self.session_start_utc<self.session_end_utc<=24):
            raise ValueError("unsafe parameters")
        if self.technical_only_no_news is not True:
            raise ValueError("high-impact USD news unverified: explicitly select technical-only research")
        return self

def simulate_ticks(ticks, config, direction_filter=0, external_events=None):
    config.validate()
    if direction_filter not in (0,1,-1):
        raise ValueError("direction filter must be 0, buy or sell")
    required={"bid","ask"}
    if not isinstance(ticks.index,pd.DatetimeIndex) or ticks.index.tz is None or not required.issubset(ticks):
        raise ValueError("UTC-indexed bid/ask tick source required")
    if not ticks.index.is_monotonic_increasing or len(ticks)==0:
        raise ValueError("unsorted or empty ticks")
    spec=BrokerLotSpec(
        config.volume_min,config.volume_step,config.volume_max,config.tick_size,
        config.tick_size*config.contract_oz*config.fx_idr_per_usd,
        2*config.commission_per_lot_side_usd*config.fx_idr_per_usd)
    cash=peak=config.starting_equity
    day_start=cash;day=None;day_lock=False;total_lock=False
    dd_max=0.;position=None;pending=None
    decisions=[];trades=[];rejections={"minlot":0,"spread":0,"session":0,"risk_lock":0,"position":0}
    renko=TickRenko(config.brick_price)
    if external_events is not None:
        # Entries for independent candle strategies require precomputed, closed-bar events.
        event_times=[pd.Timestamp(x["timestamp"]) for x in external_events]
        if any(x.tz is None for x in event_times) or event_times!=sorted(event_times):
            raise ValueError("external events must have sorted aware timestamps")
        if any(x["side"] not in (1,-1) for x in external_events):
            raise ValueError("invalid external signal side")
    event_cursor=0
    def mtm(pos,bid,ask):
        if pos is None:return cash
        close=bid if pos["side"]==1 else ask
        price_pnl=(close-pos["entry"])*pos["side"]*pos["lot"]*config.contract_oz*config.fx_idr_per_usd
        # Include full round-trip commission in equity risk to prevent optimistic DD.
        return cash+price_pnl-2*config.commission_per_lot_side_usd*pos["lot"]*config.fx_idr_per_usd
    last=None
    for ts,bid,ask in ticks[["bid","ask"]].itertuples(index=True,name=None):
        bid=float(bid);ask=float(ask)
        if not all(math.isfinite(x) for x in (bid,ask)) or bid<=0 or ask<bid:
            raise ValueError("crossed or invalid tick")
        if last is not None and ts<last:raise ValueError("timestamp regression")
        last=ts
        if day!=ts.date():
            day=ts.date()
            day_start=mtm(position,bid,ask)
            day_lock=False
        # Update equity gate *before* any prospective entry.
        equity=mtm(position,bid,ask)
        peak=max(peak,equity)
        dd_max=max(dd_max,1-equity/peak)
        if equity<=day_start*(1-config.daily_dd_pct/100):
            day_lock=True
        if equity<=peak*(1-config.total_dd_pct/100):
            total_lock=True
        if position is not None:
            side=position["side"]
            close=bid if side==1 else ask
            hit_sl=(close<=position["sl"]) if side==1 else (close>=position["sl"])
            hit_tp=(close>=position["tp"]) if side==1 else (close<=position["tp"])
            if hit_sl or hit_tp or day_lock or total_lock:
                # Sell at Bid, cover at Ask. Adverse exit slippage.
                px=close-side*config.exit_slippage_price
                # Never give a price improvement through a stop gap.
                pnl=((px-position["entry"])*side*position["lot"]*config.contract_oz
                     -2*config.commission_per_lot_side_usd*position["lot"])*config.fx_idr_per_usd
                cash+=pnl
                trades.append({**position,"exit":ts.isoformat(),"exit_price":px,
                               "reason":"stop" if hit_sl else "take" if hit_tp else "risk_lock",
                               "pnl_idr":round(pnl,2)})
                position=None
                peak=max(peak,cash)
                dd_max=max(dd_max,1-cash/peak)
                if cash<=day_start*(1-config.daily_dd_pct/100):day_lock=True
                if cash<=peak*(1-config.total_dd_pct/100):total_lock=True
        # Entry requires one later tick (not the signal-forming tick).
        if pending is not None and position is None and ts>pending["timestamp"]:
            side=pending["side"]
            if (day_lock or total_lock):
                rejections["risk_lock"]+=1
            elif not(config.session_start_utc<=ts.hour<config.session_end_utc) or ts.weekday()>=5:
                rejections["session"]+=1
            elif ask-bid>config.max_spread_price:
                rejections["spread"]+=1
            else:
                entry=(ask if side==1 else bid)+side*config.entry_slippage_price
                distance=config.stop_bricks*config.brick_price
                stop=entry-side*distance
                lot=volume_from_risk(min(cash,equity),entry,stop-side*config.exit_slippage_price,side,spec,config.risk_per_trade_pct)
                if lot<=0:
                    rejections["minlot"]+=1
                else:
                    position={"entry_time":ts.isoformat(),"signal_time":pending["timestamp"].isoformat(),
                        "side":side,"lot":lot,"entry":entry,
                        "sl":stop,"tp":entry+side*distance*config.reward_risk,
                        "risk_budget_idr":cash*config.risk_per_trade_pct/100}
            pending=None
        elif pending is not None and ts>pending["timestamp"]:
            pending=None
            rejections["position"]+=1
        event=renko.update(ts,bid,ask) if external_events is None else None
        fresh=[]
        if external_events is None:
            if event is not None:fresh.append((event.timestamp,event.side,event.bricks))
        else:
            while event_cursor<len(external_events) and event_times[event_cursor]<=ts:
                x=external_events[event_cursor]
                # Never backfill events from before the first observed tick.
                if event_times[event_cursor]>=ticks.index[0]:
                    # Event became known at a completed M5 boundary. If the
                    # exact boundary lacks a tick, queue it on first later tick;
                    # the next actual tick is the earliest allowed fill.
                    fresh.append((ts,x["side"],0))
                event_cursor+=1
        for event_ts,event_side,bricks in fresh:
            if direction_filter not in (0,event_side):continue
            decisions.append({"time":event_ts.isoformat(),"side":event_side,"bricks":bricks})
            if not(day_lock or total_lock) and position is None:
                pending={"timestamp":event_ts,"side":event_side}
    unreal=mtm(position,float(ticks.iloc[-1].bid),float(ticks.iloc[-1].ask))-cash if position else 0.
    gains=sum(max(t["pnl_idr"],0) for t in trades)
    losses=-sum(min(t["pnl_idr"],0) for t in trades)
    return {"schema":1,"training_only":True,"technical_only_no_news":True,
      "strategy":"fixed_renko_tick_reversal","entry_is_next_tick":True,
      "broker_parity":False,"risk_uses_explicit_contract_spec":True,
      "risk_pct":config.risk_per_trade_pct,"daily_dd_limit_pct":config.daily_dd_pct,
      "total_dd_limit_pct":config.total_dd_pct,"trades":len(trades),
      "signals":len(decisions),"profit_factor":gains/losses if losses else None,
      "net_closed_pnl_idr":round(cash-config.starting_equity,2),
      "final_unrealized_idr":round(unreal,2),
      "max_equity_drawdown_estimate":dd_max,
      "daily_lock_at_end":day_lock,"total_lock_at_end":total_lock,
      "open_position_at_end":position is not None,"rejected":rejections,
      "trade_ledger":trades,"event_ledger":decisions,
      "approved":False,"independent_validation":False,
      "warning":"Tick simulation does not reproduce MT5 fills, margin, historical news or full tick coverage."}
