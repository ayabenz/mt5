"""P15: checkpointable month-by-month continuous Renko execution research.

Unlike isolated monthly replay, account equity, open positions, pending signals,
Renko brick anchor, peak and drawdown locks persist across month boundaries.

This deliberately supports *only* the frozen fixed-$2 tick Renko hypothesis.
No real MT5 margin, broker OrderCalcProfit, historical USD news, or live orders.
"""
from dataclasses import asdict
from datetime import datetime,timezone
from hashlib import sha256
import json,math
from pathlib import Path
from research.g11_6.p15_p16_tick_backtest import ExecutionConfig
from research.g11_6.p14_tick_archive import validate_month
from research.g11_6.p8_p10_risk_gate import BrokerLotSpec,volume_from_risk

def config_digest(config):
    config.validate()
    return sha256(json.dumps(asdict(config),sort_keys=True).encode()).hexdigest()

class ContinuousRenko:
    def __init__(self,config,state=None):
        self.config=config.validate()
        self.digest=config_digest(config)
        self.state=state if state is not None else {
            "cash":config.starting_equity,"peak":config.starting_equity,
            "day":None,"day_start":config.starting_equity,"day_locked":False,
            "total_locked":False,"max_dd":0.,"position":None,"pending":None,
            "anchor":None,"direction":0,"last_ms":None,
            "signals":0,"trades":0,"closed_pnl_idr":0.,
            "minlot_reject":0,"spread_reject":0,"session_reject":0,
            "risk_reject":0,"position_reject":0,"trade_log":[]}
        self.spec=BrokerLotSpec(config.volume_min,config.volume_step,
            config.volume_max,config.tick_size,
            config.tick_size*config.contract_oz*config.fx_idr_per_usd,
            2*config.commission_per_lot_side_usd*config.fx_idr_per_usd)

    def equity(self,bid,ask):
        p=self.state["position"]
        if p is None:return self.state["cash"]
        price=bid if p["side"]==1 else ask
        return (self.state["cash"]+
            (price-p["entry"])*p["side"]*p["lot"]*
             self.config.contract_oz*self.config.fx_idr_per_usd
             -2*self.config.commission_per_lot_side_usd*p["lot"]*
             self.config.fx_idr_per_usd)

    def tick(self,ms,bid,ask):
        s=self.state;c=self.config
        if not isinstance(ms,int) or ms<=0 or not all(math.isfinite(float(x)) for x in (bid,ask)) or bid<=0 or ask<bid:
            raise ValueError("invalid time or crossed tick")
        last=s["last_ms"]
        if last is not None and ms<last:
            raise ValueError("out-of-order tick; no lookahead")
        dt=datetime.fromtimestamp(ms/1000,timezone.utc)
        current_day=dt.strftime("%Y-%m-%d")
        if s["day"]!=current_day:
            s["day"]=current_day
            s["day_start"]=self.equity(bid,ask)
            s["day_locked"]=False
        mark=self.equity(bid,ask)
        s["peak"]=max(s["peak"],mark)
        s["max_dd"]=max(s["max_dd"],1-mark/s["peak"])
        if mark<=s["day_start"]*(1-c.daily_dd_pct/100):
            s["day_locked"]=True
        if mark<=s["peak"]*(1-c.total_dd_pct/100):
            s["total_locked"]=True
        closed_this_tick=False
        p=s["position"]
        if p:
            price=bid if p["side"]==1 else ask
            stopped=price<=p["sl"] if p["side"]==1 else price>=p["sl"]
            taken=price>=p["tp"] if p["side"]==1 else price<=p["tp"]
            if stopped or taken or s["day_locked"] or s["total_locked"]:
                fill=price-p["side"]*c.exit_slippage_price
                pnl=((fill-p["entry"])*p["side"]*p["lot"]*c.contract_oz
                    -2*c.commission_per_lot_side_usd*p["lot"])*c.fx_idr_per_usd
                s["cash"]+=pnl
                s["closed_pnl_idr"]+=pnl
                s["trades"]+=1
                s["trade_log"].append({"entry_ms":p["entry_ms"],"exit_ms":ms,
                    "side":p["side"],"lot":p["lot"],"pnl_idr":round(pnl,2),
                    "reason":"stop" if stopped else "take" if taken else "risk_lock"})
                s["position"]=None
                closed_this_tick=True
                s["max_dd"]=max(s["max_dd"],1-s["cash"]/s["peak"])
                if s["cash"]<=s["day_start"]*(1-c.daily_dd_pct/100):
                    s["day_locked"]=True
                if s["cash"]<=s["peak"]*(1-c.total_dd_pct/100):
                    s["total_locked"]=True
        pending=s["pending"]
        if pending is not None and ms>pending["time_ms"]:
            if s["position"] is not None or closed_this_tick:
                s["position_reject"]+=1
            elif s["day_locked"] or s["total_locked"]:
                s["risk_reject"]+=1
            elif not(c.session_start_utc<=dt.hour<c.session_end_utc) or dt.weekday()>=5:
                s["session_reject"]+=1
            elif ask-bid>c.max_spread_price:
                s["spread_reject"]+=1
            else:
                side=pending["side"]
                entry=(ask if side==1 else bid)+side*c.entry_slippage_price
                sl_distance=c.stop_bricks*c.brick_price
                stop=entry-side*sl_distance
                equity=min(s["cash"],self.equity(bid,ask))
                lots=volume_from_risk(equity,entry,
                    stop-side*c.exit_slippage_price,side,self.spec,c.risk_per_trade_pct)
                if lots<=0:
                    s["minlot_reject"]+=1
                else:
                    s["position"]={"entry_ms":ms,"side":side,
                        "entry":entry,"sl":stop,
                        "tp":entry+side*sl_distance*c.reward_risk,"lot":lots}
            s["pending"]=None
        if last is not None and ms-last>72*3600*1000:
            s["anchor"]=None;s["direction"]=0
        s["last_ms"]=ms
        if s["anchor"] is None:
            s["anchor"]=float(bid)
            return
        delta=bid-s["anchor"]
        direction=1 if delta>=c.brick_price else -1 if delta<=-c.brick_price else 0
        if direction==0:return
        n=int(math.floor(abs(delta)/c.brick_price+1.e-10))
        turning=s["direction"]!=0 and direction!=s["direction"]
        if turning and n<2:return
        s["anchor"]+=direction*n*c.brick_price
        s["direction"]=direction
        if turning:
            s["signals"]+=1
            if s["position"] is None and s["pending"] is None and not(s["day_locked"] or s["total_locked"]):
                s["pending"]={"time_ms":ms,"side":direction}

    def snapshot(self,months,sha256s):
        if len(months)!=len(sha256s) or months!=sorted(set(months)):
            raise ValueError("duplicate or out-of-order month checkpoint")
        for month in months:validate_month(month)
        return {"schema":1,"config_sha256":self.digest,
            "months":months,"monthly_raw_sha256":sha256s,
            "state":self.state,
            "research_only":True,"broker_parity":False,
            "historical_news_verified":False,
            "training_only":True,"orders_sent":0,
            "independent_validation":False,"holdout_evaluated":False,
            "approved":False}

    @classmethod
    def resume(cls,config,snapshot):
        if snapshot.get("schema")!=1 or snapshot.get("config_sha256")!=config_digest(config):
            raise ValueError("incompatible or altered checkpoint")
        if not snapshot.get("research_only") or not snapshot.get("training_only") or snapshot.get("approved") is not False:
            raise ValueError("ineligible checkpoint")
        if not isinstance(snapshot.get("months"),list) or len(snapshot.get("months"))!=len(snapshot.get("monthly_raw_sha256",[])):
            raise ValueError("checkpoint chain metadata inconsistent")
        months=snapshot["months"]
        if months!=sorted(set(months)):
            raise ValueError("out-of-order checkpoint month chain")
        for month in months:validate_month(month)
        return cls(config,snapshot["state"])
