#!/usr/bin/env python3
"""Dukascopy XAUUSD M1 research simulator v3. Bar proxy, NOT MT5 execution parity.

No historical-news test, no BE/trailing or actual margin model. The input is
verified BID/ASK OHLCV. Conservative SL-first handling in same M1 candle.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

MINUTE = pd.Timedelta(minutes=1)
START_ALLOWED = pd.Timestamp("2021-01-01", tz="UTC")
END_ALLOWED = pd.Timestamp("2026-12-25", tz="UTC")


def ema(series, n):
    return series.ewm(span=n, adjust=False, min_periods=n).mean()


def rsi(series):
    change = series.diff()
    up = change.clip(lower=0).ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    down = (-change.clip(upper=0)).ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    return 100 - 100 / (1 + up / down.replace(0, np.nan))


def closed_bars(df, frequency, minutes):
    df = df.copy()
    # Never synthesize missing minutes: incomplete timeframe candles are
    # excluded by count. Retain EMA state across normal intraday/weekend
    # closures like MT5, but reset on abnormally long market/data outages.
    # Resetting after EVERY missing minute incorrectly suppresses all H1
    # EMA50 signals on Dukascopy due to daily session closures.
    df["segment"] = df.index.to_series().diff().gt(pd.Timedelta(hours=72)).cumsum().to_numpy()
    parts = []
    for _, group in df.groupby("segment", sort=True):
        bars = group.resample(frequency, label="left", closed="left").agg({
            "bid_open": "first", "bid_high": "max", "bid_low": "min",
            "bid_close": "last", "ask_open": "first", "ask_high": "max",
            "ask_low": "min", "ask_close": "last", "bid_volume": "sum",
            "ask_volume": "sum"
        })
        counts = group.bid_close.resample(frequency).count()
        bars = bars.loc[counts.eq(minutes)]
        if not bars.empty:
            bars["segment"] = int(group.segment.iloc[0])
            parts.append(bars)
    if not parts:
        raise ValueError("No complete timeframe bars")
    return pd.concat(parts).sort_index()


def indicator_bars(df):
    out = df.copy()
    frames = []
    for _, group in out.groupby("segment", sort=True):
        group = group.copy()
        group["ema20"] = ema(group.bid_close, 20)
        group["ema50"] = ema(group.bid_close, 50)
        group["rsi14"] = rsi(group.bid_close)
        prior = group.bid_close.shift()
        tr = pd.concat([
            group.bid_high - group.bid_low,
            (group.bid_high - prior).abs(),
            (group.bid_low - prior).abs()
        ], axis=1).max(axis=1)
        group["atr14"] = tr.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
        frames.append(group)
    return pd.concat(frames).sort_index()


def signals(df):
    m5 = indicator_bars(closed_bars(df, "5min", 5))
    m15 = indicator_bars(closed_bars(df, "15min", 15))
    h1 = indicator_bars(closed_bars(df, "1h", 60))
    m5["decision"] = m5.index + pd.Timedelta(minutes=5)
    for higher, duration, prefix in [(m15, 15, "m15"), (h1, 60, "h1")]:
        higher = higher[["segment", "ema20", "ema50"]].copy()
        higher["available"] = higher.index + pd.Timedelta(minutes=duration)
        higher = higher.rename(columns={"ema20": prefix + "_ema20", "ema50": prefix + "_ema50"})
        m5 = pd.merge_asof(
            m5.sort_values("decision"), higher.sort_values("available"),
            left_on="decision", right_on="available", by="segment",
            direction="backward", tolerance=pd.Timedelta(hours=4),
            suffixes=("", "_higher"),
        )
        m5 = m5.drop(columns=["segment_higher", "available"], errors="ignore")
    bullish = ((m5.ema20 > m5.ema50) & (m5.m15_ema20 > m5.m15_ema50) &
               (m5.h1_ema20 > m5.h1_ema50) &
               (m5.bid_low <= m5.ema20) & (m5.bid_close > m5.ema20) &
               (m5.bid_close > m5.bid_open) & m5.rsi14.between(52,70))
    bearish = ((m5.ema20 < m5.ema50) & (m5.m15_ema20 < m5.m15_ema50) &
               (m5.h1_ema20 < m5.h1_ema50) &
               (m5.bid_high >= m5.ema20) & (m5.bid_close < m5.ema20) &
               (m5.bid_close < m5.bid_open) & m5.rsi14.between(30,48))
    m5["signal"] = np.select([bullish, bearish], [1,-1], default=0)
    return m5.set_index("decision")[["signal", "atr14", "segment"]]


def simulate(df, decision, commission, slippage, cash=6_000_000.,
             fx=18_000., risk=.02, include_trades=False, exit_policy=None,
             diagnostic_only=False, daily_dd_limit=.05):
    """Simulate entry at first quote (M1 open) after completed M5 signal.

    In the entry minute, check STOP before TP (conservative path when OHLC
    does not reveal order). Never reopen in the same minute after a closure.
    Equity gate uses adverse M1 extremes, not only closing marks. These
    approximations cannot replace tick-level broker execution.
    """
    if not (0 < daily_dd_limit <= .05):
        raise ValueError("Invalid daily drawdown limit")
    if type(diagnostic_only) is not bool:
        raise ValueError("diagnostic_only must be boolean")
    if diagnostic_only and risk != .001:
        raise ValueError("Diagnostic-only mode requires exactly 0.1% risk per trade")
    if not (0 < risk <= .02 and fx > 0 and cash > 0 and commission >= 0 and slippage >= 0):
        raise ValueError("Invalid risk/currency/cost inputs")
    if exit_policy is None:
        sl_atr,rr=1.5,1.5
    else:
        if (type(exit_policy) is not dict or set(exit_policy)!={"sl_atr","reward_risk"}
            or type(exit_policy["sl_atr"]) not in (int,float)
            or type(exit_policy["reward_risk"]) not in (int,float)
            or float(exit_policy["sl_atr"]) not in (.75,1.,1.5,2.,2.5,3.)
            or float(exit_policy["reward_risk"]) not in (1.,1.25,1.5,2.,2.5,3.)):
            raise ValueError("Unsafe or malformed exit policy")
        sl_atr,rr=float(exit_policy["sl_atr"]),float(exit_policy["reward_risk"])
    initial = cash
    peak = cash
    day_start = cash
    last_day = None
    halted = False
    day_blocked = False
    pos = None
    trades = []
    risk_events = []
    rejected = dict(minlot=0, spread=0, invalid_signal=0, daily_limit=0,
                    max_dd=0)
    dd_max = 0.
    eligible = 0
    entry_bar_stops = 0
    entry_bar_takes = 0
    gap_stops = 0
    diagnostic_daily_recorded=None
    diagnostic_total_recorded=False

    def unrealized(bar, p, adverse=False, at_open=False):
        if p is None:
            return 0.
        if p["dir"] == 1:
            px = bar.bid_low if adverse else bar.bid_open if at_open else bar.bid_close
        else:
            px = bar.ask_high if adverse else bar.ask_open if at_open else bar.ask_close
        return (px-p["entry"])*p["dir"]*p["lot"]*100*fx - commission*p["lot"]*2*fx

    def exit_decision(bar, p):
        side_open = bar.bid_open if p["dir"] == 1 else bar.ask_open
        high = bar.bid_high if p["dir"] == 1 else bar.ask_high
        low = bar.bid_low if p["dir"] == 1 else bar.ask_low
        stopped = low <= p["sl"] if p["dir"] == 1 else high >= p["sl"]
        taken = high >= p["tp"] if p["dir"] == 1 else low <= p["tp"]
        if not (stopped or taken):
            return None
        # Gap-through stop uses first available bar quote, never fill at
        # a more favorable SL than observed opening side quote.
        px = p["sl"] if stopped else p["tp"]
        if stopped:
            px = min(px,side_open) if p["dir"] == 1 else max(px,side_open)
        return ("stop" if stopped else "take"), px, (stopped and px != p["sl"])

    for bar in df.itertuples():
        ts=bar.Index
        if ts.date() != last_day:
            last_day=ts.date()
            day_start=cash+unrealized(bar,pos,at_open=True)
            day_blocked=day_start <= 0
        closed_this_bar=False
        entry_this_bar=False
        if pos is not None:
            fill=exit_decision(bar,pos)
            if fill is not None:
                reason,px,gapped=fill
                px-=pos["dir"]*slippage
                pnl=((px-pos["entry"])*pos["dir"]*pos["lot"]*100
                     -2*commission*pos["lot"])*fx
                cash+=pnl
                if gapped:
                    gap_stops+=1
                trades.append(dict(entry=pos["time"].isoformat(),
                                   exit=ts.isoformat(), pnl_idr=round(pnl,2),
                                   lot=pos["lot"],direction=pos["dir"],
                                   reason=reason,entry_hour_utc=pos["time"].hour,
                                   exit_on_entry_bar=ts==pos["time"],
                                   realized_r_multiple=round(pnl/pos["risk_budget_idr"],6),
                                   entry_atr14=pos["entry_atr14"],
                                   features=pos["source_features"]))
                pos=None
                closed_this_bar=True
        adverse_equity=cash+unrealized(bar,pos,adverse=True)
        peak=max(peak,cash)
        dd_max=max(dd_max,(peak-min(cash,adverse_equity))/peak)
        if adverse_equity<=day_start*(1-daily_dd_limit) or cash<=day_start*(1-daily_dd_limit):
            if (not day_blocked and
                (not diagnostic_only or diagnostic_daily_recorded!=ts.date())):
                risk_events.append({"time":ts.isoformat(),"type":"daily_limit"})
                if diagnostic_only:diagnostic_daily_recorded=ts.date()
            if not diagnostic_only:
                day_blocked=True
        if min(cash,adverse_equity)<=initial*.90 or dd_max>=.10:
            if not halted and (not diagnostic_only or not diagnostic_total_recorded):
                risk_events.append({"time":ts.isoformat(),"type":"max_10pct"})
                if diagnostic_only:diagnostic_total_recorded=True
            if not diagnostic_only:
                halted=True
        if closed_this_bar or pos is not None or halted or day_blocked:
            continue
        if ts not in decision.index:
            continue
        row=decision.loc[ts]
        direction=int(row["signal"])
        if direction==0 or not (8<=ts.hour<=20):
            continue
        eligible+=1
        spread=bar.ask_open-bar.bid_open
        if spread<0 or spread>.50:
            rejected["spread"]+=1
            continue
        entry=(bar.ask_open if direction==1 else bar.bid_open)+direction*slippage
        atr=float(row["atr14"])
        dist=sl_atr*atr
        if "sr_sl_price" in row.index and pd.notna(row["sr_sl_price"]):
            dist=(entry-float(row["sr_sl_price"]))*direction
        # TP must be priced relative to the FINAL stop distance, not
        # the preliminary 1.5*ATR stop replaced by zone boundaries.
        target=rr*dist
        if "sr_tp_price" in row.index and pd.notna(row["sr_tp_price"]):
            target=(float(row["sr_tp_price"])-entry)*direction
        # Fail closed for malformed S/R exits and implausible reward distances.
        if (not all(map(math.isfinite,(dist,target,atr))) or atr<=0 or
            dist < .25*atr or dist>4*atr or target < 1.5*dist or
            target>12*atr):
            rejected["invalid_signal"]+=1
            continue
        per_lot_loss=(dist+slippage)*100*fx+2*commission*fx
        budget=max(0.,min(cash,adverse_equity))*risk
        # Shadow fractional lots avoid minimum-lot censoring at 0.1% risk;
        # they are NOT executable broker lots or an alternative EA policy.
        lot=(budget/per_lot_loss if diagnostic_only else
             math.floor((budget/per_lot_loss)*100+1e-10)/100)
        if lot<(1e-12 if diagnostic_only else .01):
            rejected["minlot"]+=1
            continue
        pos=dict(risk_budget_idr=lot*per_lot_loss,entry_atr14=float(row["atr14"]),
                 entry=entry,sl=entry-direction*dist,
                 tp=entry+direction*target,lot=min(lot,100),
                 dir=direction,time=ts,
                 source_features={k:float(row[k]) for k in
                    ("rel_volume","body_strength","trend_sep_atr") if k in row.index})
        entry_this_bar=True
        # The signal is from the completed preceding M5 bar. The order
        # enters at THIS M1 OPEN; a stop or take inside this same candle
        # must be counted. When both touch, STOP has priority.
        fill=exit_decision(bar,pos)
        if fill is not None:
            reason,px,gapped=fill
            px-=pos["dir"]*slippage
            pnl=((px-pos["entry"])*pos["dir"]*pos["lot"]*100
                 -2*commission*pos["lot"])*fx
            cash+=pnl
            entry_bar_stops+=int(reason=="stop")
            entry_bar_takes+=int(reason=="take")
            gap_stops+=int(gapped)
            trades.append(dict(entry=pos["time"].isoformat(),
                               exit=ts.isoformat(),pnl_idr=round(pnl,2),
                               lot=pos["lot"],direction=pos["dir"],
                               reason=reason,entry_hour_utc=ts.hour,
                               exit_on_entry_bar=True,
                               realized_r_multiple=round(pnl/pos["risk_budget_idr"],6),
                               entry_atr14=pos["entry_atr14"],
                               features=pos["source_features"]))
            pos=None
            peak=max(peak,cash)
            dd_max=max(dd_max,(peak-cash)/peak)
            if not diagnostic_only and cash<=day_start*(1-daily_dd_limit):
                day_blocked=True
            if not diagnostic_only and (cash<=initial*.90 or dd_max>=.10):
                halted=True
        else:
            adverse_equity=cash+unrealized(bar,pos,adverse=True)
            dd_max=max(dd_max,(peak-adverse_equity)/peak)
            if not diagnostic_only and adverse_equity<=day_start*(1-daily_dd_limit):
                day_blocked=True
            if not diagnostic_only and (adverse_equity<=initial*.90 or dd_max>=.10):
                halted=True
    final_unrealized=0.
    if pos is not None:
        final_unrealized=unrealized(df.iloc[-1],pos)
    gp=sum(max(0,t["pnl_idr"]) for t in trades)
    gl=-sum(min(0,t["pnl_idr"]) for t in trades)
    result=dict(initial_equity_idr=initial,closed_equity_idr=round(cash,2),
                net_closed_pnl_idr=round(cash-initial,2),
                estimated_end_equity_idr=round(cash+final_unrealized,2),
                profit_factor=gp/gl if gl else None,
                win_rate=sum(t["pnl_idr"]>0 for t in trades)/len(trades) if trades else None,
                trades=len(trades),max_equity_drawdown_estimate=dd_max,
                halted_by_total_dd=halted,day_blocked_at_end=day_blocked,
                rejected=rejected,eligible_signals=eligible,
                open_position_at_end=pos is not None,
                entry_bar_stops=entry_bar_stops,
                entry_bar_takes=entry_bar_takes,
                gap_stops=gap_stops,
                risk_events=risk_events,
                assumption_warning="Entry-minute bid/ask OHLC stop-first; intrabar path unknown, tick parity unverified",
                trading_strategy_proven=False,
                diagnostic_only=diagnostic_only,
                shadow_fractional_lots=diagnostic_only,
                risk_per_trade_pct=risk*100,
                drawdown_limits_enforced=not diagnostic_only,
                valid_for_ea_promotion=not diagnostic_only,
                evaluated_to_end_of_input=True)
    if include_trades:
        result["trade_ledger"]=trades
    return result

def main():
    p = argparse.ArgumentParser()
    p.add_argument("inputs", nargs="+", type=Path)
    p.add_argument("--start", required=True)
    p.add_argument("--end", required=True)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--commission-per-lot-side-usd", type=float, required=True)
    p.add_argument("--slippage-usd-per-oz", type=float, required=True)
    p.add_argument("--technical-only-no-news", action="store_true")
    a = p.parse_args()
    if not a.technical_only_no_news:
        p.error("Fail-closed: historical USD news dataset not provided; explicit research-only flag required")
    if min(a.commission_per_lot_side_usd,a.slippage_usd_per_oz) < 0:
        p.error("Costs cannot be negative")
    start, end = pd.Timestamp(a.start, tz="UTC"),pd.Timestamp(a.end, tz="UTC")
    if not (START_ALLOWED <= start < end <= END_ALLOWED):
        p.error("Window outside supported historical data")
    # Only read shards that overlap the requested period; never expose holdout
    # to feature construction or strategy selection.
    selected = [file for file in a.inputs if start.year-1 <= int(file.stem) <= end.year]
    if not selected:
        p.error("No matching years")
    frame = pd.concat([pd.read_parquet(file) for file in selected]).sort_index()
    frame = frame.loc[(frame.index >= start) & (frame.index < end)]
    required = {"bid_open","bid_high","bid_low","bid_close",
                "ask_open","ask_high","ask_low","ask_close","bid_volume","ask_volume"}
    if frame.empty or len(frame) < 1000 or not required.issubset(frame.columns):
        raise ValueError("Insufficient or malformed OHLCV")
    if frame.index.has_duplicates or frame.index.tz is None:
        raise ValueError("Duplicate or naive timestamps")
    if (frame.ask_open < frame.bid_open).any() or (frame.ask_close < frame.bid_close).any():
        raise ValueError("Crossed quotes")
    calculated = signals(frame)
    result = simulate(frame,calculated,a.commission_per_lot_side_usd,a.slippage_usd_per_oz)
    result.update(window_start=a.start,window_end_exclusive=a.end,
                  bars_m1=len(frame),m5_signal_count=int((calculated.signal != 0).sum()),
                  commission_usd_per_lot_side=a.commission_per_lot_side_usd,
                  slippage_usd_per_oz=a.slippage_usd_per_oz,
                  model="EMA20/50 RSI14 ATR14 M5 M15 H1, gap-reset, technical only",
                  no_news_filter=True,no_break_even_or_trailing=True,
                  no_margin_swap_or_OrderCalcProfit=True,no_mt5_parity=True)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print("DUKASCOPY_V2_RESULT",json.dumps(result,sort_keys=True))


if __name__ == "__main__":
    main()
