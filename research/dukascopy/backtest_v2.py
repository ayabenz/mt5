#!/usr/bin/env python3
"""Dukascopy XAUUSD M1 research simulator v2. Bar proxy, NOT MT5 execution parity.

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
             fx=18_000., risk=.01, include_trades=False):
    cash_start = cash
    peak = cash
    daily_equity_start = cash
    day = None
    halted = False
    day_blocked = False
    pos = None
    trades = []
    rejects = dict(minlot=0, spread=0, daily_limit=0, max_dd=0,
                   gap=0, invalid_signal=0)
    worst_dd = 0.0
    signals_seen = 0
    for bar in df.itertuples():
        ts = bar.Index
        if ts.date() != day:
            day = ts.date()
            daily_equity_start = cash if pos is None else cash + (
                ((bar.bid_open if pos["dir"] == 1 else bar.ask_open) - pos["entry"])
                * pos["dir"] * pos["lot"] * 100 * fx)
            day_blocked = False
        if pos is not None:
            side_open = bar.bid_open if pos["dir"] == 1 else bar.ask_open
            side_high = bar.bid_high if pos["dir"] == 1 else bar.ask_high
            side_low = bar.bid_low if pos["dir"] == 1 else bar.ask_low
            # Gap-through stop fills at worse available opening price, not stop level.
            stop = side_low <= pos["sl"] if pos["dir"] == 1 else side_high >= pos["sl"]
            take = side_high >= pos["tp"] if pos["dir"] == 1 else side_low <= pos["tp"]
            if stop or take:
                exit_px = pos["sl"] if stop else pos["tp"]
                if stop:
                    exit_px = min(exit_px, side_open) if pos["dir"] == 1 else max(exit_px, side_open)
                exit_px -= pos["dir"] * slippage
                pnl = ((exit_px - pos["entry"]) * pos["dir"] * pos["lot"] * 100
                       - 2 * commission * pos["lot"]) * fx
                cash += pnl
                trades.append(dict(entry=pos["time"].isoformat(),
                                   exit=ts.isoformat(), pnl_idr=round(pnl,2),
                                   lot=pos["lot"], direction=pos["dir"],
                                   reason="stop" if stop else "take",
                                   features=pos["source_features"],
                                   entry_hour_utc=pos["time"].hour))
                pos = None
        marked = cash
        if pos is not None:
            mark = bar.bid_low if pos["dir"] == 1 else bar.ask_high
            marked += (mark - pos["entry"]) * pos["dir"] * pos["lot"] * 100 * fx
        # This is a conservative per-minute adverse-extreme estimate,
        # not a true tick-level equity path.
        if marked > peak:
            peak = marked
        worst_dd = max(worst_dd, (peak - marked) / peak)
        if marked <= daily_equity_start * .97:
            day_blocked = True
        if marked <= cash_start * .90 or worst_dd >= .10:
            halted = True
        if pos is not None or halted or day_blocked:
            continue
        if ts not in decision.index:
            continue
        signal = decision.loc[ts]
        direction = int(signal["signal"])
        if direction == 0 or not (8 <= ts.hour <= 20):
            continue
        signals_seen += 1
        spread = bar.ask_open - bar.bid_open
        if spread < 0 or spread > .50:
            rejects["spread"] += 1
            continue
        distance = 1.5 * float(signal["atr14"])
        if not math.isfinite(distance) or distance <= 0:
            rejects["invalid_signal"] += 1
            continue
        entry = (bar.ask_open if direction == 1 else bar.bid_open) + direction * slippage
        # Risk capital includes two commissions and potential adverse slippage.
        per_lot_loss = (distance + slippage) * 100 * fx + 2 * commission * fx
        lot = math.floor(cash * risk / per_lot_loss * 100 + 1e-10) / 100
        if lot < .01:
            rejects["minlot"] += 1
            continue
        lot = min(lot,100)
        pos = dict(entry=entry, sl=entry-direction*distance,
                   tp=entry+direction*1.5*distance,
                   lot=lot, dir=direction, time=ts,
                   source_features={name: float(signal[name]) for name in
                     ("rel_volume", "body_strength", "trend_sep_atr") if name in signal.index})
        # Same-minute execution is processed on NEXT iteration to avoid
        # checking the entire entry candle AFTER entry; caveat: this misses
        # within-entry-minute TP/SL. Must use ticks to resolve this.
    if pos is not None:
        close = df.iloc[-1]
        mark = close.bid_close if pos["dir"] == 1 else close.ask_close
        final_unrealized = (mark-pos["entry"])*pos["dir"]*pos["lot"]*100*fx
    else:
        final_unrealized = 0.
    gain = sum(max(0,t["pnl_idr"]) for t in trades)
    loss = -sum(min(0,t["pnl_idr"]) for t in trades)
    result = dict(initial_equity_idr=cash_start, closed_equity_idr=round(cash,2),
                net_closed_pnl_idr=round(cash-cash_start,2),
                estimated_end_equity_idr=round(cash+final_unrealized,2),
                profit_factor=gain/loss if loss else None,
                win_rate=sum(t["pnl_idr"]>0 for t in trades)/len(trades) if trades else None,
                trades=len(trades), max_equity_drawdown_estimate=worst_dd,
                halted_by_total_dd=halted, day_blocked_at_end=day_blocked,
                rejected=rejects, eligible_signals=signals_seen,
                open_position_at_end=pos is not None,
                assumption_warning="Entry-minute excursions omitted; tick parity unverified",
                trading_strategy_proven=False)
    if include_trades:
        result["trade_ledger"] = trades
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
