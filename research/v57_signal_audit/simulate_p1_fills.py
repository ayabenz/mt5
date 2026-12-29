#!/usr/bin/env python3
"""Conservative observational fill simulator from MT5 P0 events + tick BID/ASK.
NO broker orders, no parameter optimization, no claim of MetaTrader execution parity.
Fails closed if metadata lacks broker-calculated profit conversion or history is incomplete.
"""
import argparse,csv,json,math,os,pathlib
from collections import Counter
from decimal import Decimal,ROUND_FLOOR
from news_guard import USDNews

def money(x): return round(x,8)
def read_events(path):
    with open(path,encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    if not rows: raise ValueError("Missing P0 events")
    rows.sort(key=lambda r:(int(r["tick_time_msc"]),int(r["event_seq"])))
    return rows
def metadata(path):
    with open(path,encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    if len(rows)!=1:raise ValueError("Expected one symbol metadata row")
    m=rows[0]
    for k in ("profit_1lot_for_price_1","volume_min","volume_max","volume_step","tick_size"):
        try: v=float(m[k])
        except (KeyError,ValueError):raise ValueError("Invalid broker metadata: "+k)
        if not (math.isfinite(v) and v>0):raise ValueError("Invalid positive metadata: "+k)
    return m
def read_dynamic_risk(path):
    if not path: return []
    with open(path,encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    required={"time_msc","profit_buy_1lot_per_1","profit_sell_1lot_per_1","margin_buy_1lot","margin_sell_1lot"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError("Missing MT5 dynamic OrderCalcProfit/OrderCalcMargin samples")
    previous=-1
    for r in rows:
        ts=int(r["time_msc"])
        if ts<=0 or ts<previous: raise ValueError("Nonmonotonic MT5 risk metadata")
        previous=ts
    return rows
def floored_lot(requested,minimum,maximum,step):
    if requested<minimum-1e-10:return 0.0
    num=math.floor((min(requested,maximum)-minimum+1e-10)/step)
    return round(minimum+num*step,8)
def validate_inputs(a):
    if a.slippage<0 or a.commission_per_lot<0 or a.capital<=0:raise ValueError("Invalid cost or capital")
    if a.risk<=0 or a.risk>0.01:raise ValueError("Risk cannot exceed 1%")
    if not 0<a.daily_dd<=.03 or not 0<a.max_dd<=.10:raise ValueError("Drawdown limits must not exceed 3%/10%")
    if a.checkpoint_interval<1:raise ValueError("checkpoint interval must be positive")
def checkpoint(path,data):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,sort_keys=True),encoding="utf-8")
    os.replace(tmp,path)
def simulate(args):
    validate_inputs(args)
    m=metadata(args.metadata)
    events=read_events(args.events)
    risk_rows=read_dynamic_risk(getattr(args,"dynamic_risk_file",None))
    news_file=getattr(args,"news_csv",None)
    news=USDNews(news_file,getattr(args,"news_coverage",None)) if news_file else None
    if getattr(args,"require_news",False) and news is None:
        raise ValueError("NEWS_FILTER_FAIL_CLOSED: historical USD dataset not present")
    if getattr(args,"require_exhaustive_news",False):
        if not news or news.completeness!="VERIFIED_ALL_METAQUOTES_USD_HIGH_MARCH2025":
            raise ValueError("NEWS_FILTER_FAIL_CLOSED: complete March 2025 MetaQuotes high-impact archive missing")
    point=float(m.get("point",0) or 0)
    stops_level=int(m.get("stops_level",0) or 0)
    trade_mode=int(m.get("trade_mode",-1) or -1)
    if getattr(args,"require_broker_rules",False):
        if point<=0 or "trade_mode" not in m or "stops_level" not in m:
            raise ValueError("BROKER_RULES_FAIL_CLOSED: trade mode, point and stop distance missing")
        if trade_mode<=0:
            raise ValueError("BROKER_RULES_FAIL_CLOSED: custom symbol does not permit buying/selling")

    risk_index=0
    coeff=float(m["profit_1lot_for_price_1"])
    minimum=float(m["volume_min"]);maximum=float(m["volume_max"]);step=float(m["volume_step"])
    ticksize=float(m["tick_size"])
    # Risk cash is re-evaluated from current equity at each activation, no martingale.
    # coeff was sampled using terminal OrderCalcProfit(1 lot, 1.0 price unit);
    # conversion can move over time: this approximation is not verified MQL5 order parity.
    signal_idx=0; count=0; last_t=-1; equity=args.capital
    peak=args.capital;start_day_equity=args.capital;current_day=None
    pending=[]; position=None; trades=[]; reasons=Counter()
    activation={}; classified={}
    prev_close=None;max_drawdown=0.;min_equity=args.capital
    settings=dict(capital=args.capital,risk=args.risk,daily_dd=args.daily_dd,max_dd=args.max_dd,
      slippage=args.slippage,commission_per_lot=args.commission_per_lot,
      news_status=news.completeness if news else "NOT_APPLIED",
      news_digest=__import__("hashlib").sha256(pathlib.Path(news_file).read_bytes()).hexdigest() if news_file else None,
      metadata_digest=__import__("hashlib").sha256(pathlib.Path(args.metadata).read_bytes()).hexdigest(),
      broker_rules=getattr(args,"require_broker_rules",False))
    run_fingerprint=__import__("hashlib").sha256(json.dumps(settings,sort_keys=True).encode()).hexdigest()
    checkpoint_file=pathlib.Path(args.checkpoint)
    if args.resume and checkpoint_file.exists():
        c=json.loads(checkpoint_file.read_text(encoding="utf-8"))
        if c.get("version")!=1 or c.get("run_fingerprint")!=run_fingerprint or c.get("events_digest")!=__import__("hashlib").sha256(pathlib.Path(args.events).read_bytes()).hexdigest():
            raise ValueError("Checkpoint is for a different event log")
        count=c["ticks_processed"];signal_idx=c["signal_idx"];last_t=c["last_tick"]
        equity=c["equity"];peak=c["peak"];start_day_equity=c["start_day_equity"];current_day=c["current_day"]
        pending=c["pending"];position=c["position"];trades=c["trades"];reasons=Counter(c["reasons"])
        risk_index=c.get("risk_index",0)
        activation=c["activation"];classified=c["classified"]
        max_drawdown=c["max_drawdown"];min_equity=c["min_equity"]
    event_digest=__import__("hashlib").sha256(pathlib.Path(args.events).read_bytes()).hexdigest()
    def state():
        return dict(version=1,run_fingerprint=run_fingerprint,events_digest=event_digest,ticks_processed=count,signal_idx=signal_idx,
          last_tick=last_t,equity=equity,peak=peak,start_day_equity=start_day_equity,
          current_day=current_day,pending=pending,position=position,trades=trades,risk_index=risk_index,
          reasons=dict(reasons),activation=activation,classified=classified,
          max_drawdown=max_drawdown,min_equity=min_equity)
    def estimate_close(pos,bid,ask):
        price=(bid-args.slippage if pos["direction"]==1 else ask+args.slippage)
        pnl=(price-pos["entry"])*pos["direction"]*pos["lots"]*pos.get("coeff",coeff)
        return price,pnl
    def close(pos,t,bid,ask,reason):
        nonlocal equity,position,peak,min_equity,max_drawdown
        price,pnl=estimate_close(pos,bid,ask)
        commission=args.commission_per_lot*pos["lots"]*2
        net=pnl-commission
        equity+=net
        trades.append(dict(setup_id=pos["setup_id"],kind=pos["kind"],direction=pos["direction"],
           lots=pos["lots"],entry_msc=pos["entry_msc"],exit_msc=t,
           entry=pos["entry"],exit=price,sl=pos["sl"],tp=pos["tp"],reason=reason,
           gross=money(pnl),commission=money(commission),net=money(net),equity=money(equity),
           initial_risk=money(pos["initial_risk"])))
        peak=max(peak,equity);min_equity=min(min_equity,equity)
        max_drawdown=max(max_drawdown,1-equity/peak)
        position=None
    def do_event(row):
        phase=row["phase"];sid=row["setup_id"]
        if phase=="ACTIVATED" and row["kind"] in ("MAIN","COUNTER","ALT"):
            activation[sid]=row
        elif phase.startswith("CREATED_"):
            classified[sid]=phase
            # A setup already beyond threshold at creation is not valid for entry.
            if phase=="CREATED_BEYOND_THRESHOLD":reasons["created_beyond_threshold"]+=1
            elif news and news.blocked(int(row["tick_time_msc"])):
                reasons["news_signal_suppressed"]+=1
            else:pending.append(sid)
        elif phase in ("MISSED_POST_ACTIVATION","SL_NO_FILL","TP2_NO_FILL","TP1_NO_FILL","TIME_EXPIRY"):
            # Once missed/expired, no new entry is permitted. Existing fills retain their trade lifecycle.
            if sid in pending:pending.remove(sid)
    with open(args.ticks,encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not {"time_msc","bid","ask"}.issubset(reader.fieldnames or []):
            raise ValueError("Tick CSV missing time_msc/bid/ask")
        seen=0
        for row in reader:
            seen+=1
            if seen<=count: continue
            t=int(row["time_msc"]);bid=float(row["bid"]);ask=float(row["ask"])
            if t<last_t:raise ValueError("Nonmonotonic raw ticks")
            if not (0<bid<=ask and math.isfinite(bid) and math.isfinite(ask)):
                raise ValueError("Invalid market quote")
            last_t=t;count=seen
            while risk_index<len(risk_rows) and int(risk_rows[risk_index]["time_msc"])<=t:
                risk_index+=1
            # The P0 logger is called after the current tick; events at the same msc
            # are activated AFTER processing that tick, even if multiple quote ticks share a stamp.
            while signal_idx<len(events) and int(events[signal_idx]["tick_time_msc"])<t:
                do_event(events[signal_idx]);signal_idx+=1
            day=__import__("datetime").datetime.fromtimestamp(t//1000,__import__("datetime").timezone.utc).date().isoformat()
            if day!=current_day:
                current_day=day;start_day_equity=equity
            if position:
                mark_pnl=estimate_close(position,bid,ask)[1]-2*args.commission_per_lot*position["lots"]
                mark_equity=equity+mark_pnl
                min_equity=min(min_equity,mark_equity)
                max_drawdown=max(max_drawdown,1-mark_equity/peak)
                if mark_equity<=start_day_equity*(1-args.daily_dd):close(position,t,bid,ask,"DAILY_DD_EXIT")
                elif mark_equity<=peak*(1-args.max_dd):close(position,t,bid,ask,"MAX_DD_EXIT")
                else:
                    px=bid if position["direction"]==1 else ask
                    stop=(px<=position["sl"] if position["direction"]==1 else px>=position["sl"])
                    target=(px>=position["tp"] if position["direction"]==1 else px<=position["tp"])
                    if stop:close(position,t,bid,ask,"SL")
                    elif target:close(position,t,bid,ask,"TP2")
            if not position and pending:
                # One position per symbol, FIFO candidate selection. Do not fill on the originating tick.
                for sid in list(pending):
                    activation_row=activation[sid]
                    if t<=int(activation_row["tick_time_msc"]):continue
                    d=int(activation_row["direction"])
                    lo=float(activation_row["zone_low"]);hi=float(activation_row["zone_high"])
                    entry=(ask+args.slippage if d==1 else bid-args.slippage)
                    if lo<=entry<=hi:
                        if news and news.blocked(t):
                            reasons["news_candidate_blocked"]+=1
                            continue
                        sl=float(activation_row["sl"]);tp=float(activation_row["tp2"])
                        if getattr(args,"require_broker_rules",False):
                            # Round *away* from entry, never towards optimistic stop/target levels.
                            if d==1:
                                sl=math.floor((sl+1e-10)/ticksize)*ticksize
                                tp=math.ceil((tp-1e-10)/ticksize)*ticksize
                            else:
                                sl=math.ceil((sl-1e-10)/ticksize)*ticksize
                                tp=math.floor((tp+1e-10)/ticksize)*ticksize
                            if trade_mode==1 and d==-1 or trade_mode==2 and d==1 or trade_mode==3:
                                pending.remove(sid);reasons["broker_direction_not_allowed"]+=1;continue
                            if not (int(m.get("order_mode","0")) & 1):
                                pending.remove(sid);reasons["broker_market_order_not_allowed"]+=1;continue
                            # Stops-level measured against the executable close-side quote.
                            reference=bid if d==1 else ask
                            stop_distance=(reference-sl if d==1 else sl-reference)
                            target_distance=(tp-reference if d==1 else reference-tp)
                            if stops_level>0 and (stop_distance<stops_level*point or target_distance<stops_level*point):
                                pending.remove(sid);reasons["broker_min_stop_distance"]+=1;continue
                        if (d==1 and sl>=entry) or (d==-1 and sl<=entry):
                            pending.remove(sid);reasons["invalid_stop"]+=1;continue
                        coeff_entry=coeff; margin_one_lot=None
                        if risk_rows:
                            if risk_index==0:
                                pending.remove(sid);reasons["risk_metadata_not_asof"]+=1;continue
                            snapshot=risk_rows[risk_index-1]
                            side="buy" if d==1 else "sell"
                            try:
                                coeff_entry=float(snapshot["profit_"+side+"_1lot_per_1"])
                                margin_one_lot=float(snapshot["margin_"+side+"_1lot"])
                            except ValueError:
                                pending.remove(sid);reasons["risk_metadata_missing"]+=1;continue
                            if not all(math.isfinite(x) and x>0 for x in (coeff_entry,margin_one_lot)):
                                pending.remove(sid);reasons["risk_metadata_invalid"]+=1;continue
                        risk_one_lot=abs(entry-sl)*coeff_entry+2*args.commission_per_lot
                        headroom=min(args.risk*equity, equity-start_day_equity*(1-args.daily_dd), equity-peak*(1-args.max_dd))
                        lots=floored_lot(headroom/risk_one_lot,minimum,maximum,step) if risk_one_lot>0 and headroom>0 else 0
                        pending.remove(sid)
                        if lots==0:reasons["below_min_lot"]+=1;continue
                        if margin_one_lot is not None and lots*margin_one_lot>equity:
                            reasons["insufficient_modelled_margin"]+=1;continue
                        if equity<=start_day_equity*(1-args.daily_dd) or equity<=peak*(1-args.max_dd):
                            reasons["dd_block"]+=1;continue
                        if not (d==1 and tp>entry or d==-1 and tp<entry):
                            reasons["invalid_target"]+=1;continue
                        position=dict(setup_id=sid,kind=activation_row["kind"],direction=d,lots=lots,
                          entry_msc=t,entry=entry,sl=sl,tp=tp,
                          initial_risk=lots*risk_one_lot,coeff=coeff_entry)
                        reasons["filled"]+=1
                        break
            if count%args.checkpoint_interval==0:checkpoint(checkpoint_file,state())
    # Any event after last raw tick cannot cause a trade; fail closed for mismatch.
    if signal_idx < len(events):
        if int(events[signal_idx]["tick_time_msc"])>last_t:
            raise ValueError("Event log extends beyond tick capture")
    checkpoint(checkpoint_file,state())
    return {"status":"RESEARCH_ESTIMATED_FILLS_NOT_MT5_EXECUTION_PARITY",
      "symbol":m["symbol"],"account_currency":m["currency_account"],
      "quote_count":count,"event_count":len(events),"filled":len(trades)+(1 if position else 0),
      "closed_trades":len(trades),"open_position_at_end":bool(position),
      "equity_start":args.capital,"equity_end_realized":money(equity),
      "net_realized":money(equity-args.capital),
      "max_observed_mark_to_market_dd":round(max_drawdown,6),
      "reasons":dict(reasons),"dynamic_risk_samples":len(risk_rows),
      "news_filter_status":(news.completeness if news else "NOT_APPLIED"),
      "historical_news_events":(len(news.events) if news else 0),
      "broker_rules_status":("ENFORCED_STOPS_TICK_MODE_NO_ORDER_RET_CODE" if getattr(args,"require_broker_rules",False) else "RESEARCH_ONLY_NOT_VERIFIED"),
      "commission_status":"USER_SPECIFIED_SCENARIO_NOT_ACCOUNT_VERIFIED",
      "commission_per_lot_per_side":args.commission_per_lot,
      "model":"zone touch only; forward tick required; one position; sampled M5 OrderCalcProfit and OrderCalcMargin when supplied; spread/commission/slippage; 1% risk; 3% day, 10% peak limits; no orders",
      "limitations":["No full bar-by-bar M5 replay; based on P0 events only",
         "OrderCalcProfit coefficient sampled at M5 transitions (if supplied), not on every individual fill",
         "Margin estimate uses sampled OrderCalcMargin when supplied; no live leverage/stop-out parity",
         "No persistent MT5 indicator setup state; checkpoint covers this offline simulator only",
         "No real-world fill guarantee; no independent holdout evaluation"],
      "trades":trades}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--ticks",required=True)
    p.add_argument("--events",required=True)
    p.add_argument("--metadata",required=True)
    p.add_argument("--dynamic-risk-file",default=None)
    p.add_argument("--checkpoint",required=True)
    p.add_argument("--report",required=True)
    p.add_argument("--resume",action="store_true")
    p.add_argument("--capital",type=float,default=1000000)
    p.add_argument("--risk",type=float,default=.01)
    p.add_argument("--daily-dd",type=float,default=.03)
    p.add_argument("--max-dd",type=float,default=.10)
    p.add_argument("--slippage",type=float,default=.02)
    p.add_argument("--commission-per-lot",type=float,default=0)
    p.add_argument("--news-csv",default=None)
    p.add_argument("--news-coverage",default=None)
    p.add_argument("--require-news",action="store_true")
    p.add_argument("--require-exhaustive-news",action="store_true")
    p.add_argument("--require-broker-rules",action="store_true")
    p.add_argument("--checkpoint-interval",type=int,default=100000)
    args=p.parse_args()
    result=simulate(args)
    pathlib.Path(args.report).write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="trades"},indent=2))
if __name__=="__main__":main()
