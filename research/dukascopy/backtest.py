#!/usr/bin/env python3
"""Research-only XAUUSD bar execution proxy. NOT MT5 parity or tick backtest."""
import argparse
import json
import math
from pathlib import Path
import numpy as np
import pandas as pd

def ema(s, n):
    return s.ewm(span=n, adjust=False, min_periods=n).mean()

def rsi(s, n=14):
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1/n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))

def candles(df, frequency, expected):
    result = df.resample(frequency, label="left", closed="left").agg({
        "bid_open": "first", "bid_high": "max", "bid_low": "min", "bid_close": "last",
        "ask_open": "first", "ask_high": "max", "ask_low": "min", "ask_close": "last"})
    counts = df["bid_close"].resample(frequency).count()
    return result.loc[counts.eq(expected)].copy()

def indicators(df):
    df = df.copy()
    df["ema20"] = ema(df.bid_close, 20)
    df["ema50"] = ema(df.bid_close, 50)
    return df

def build_signals(df):
    m5 = indicators(candles(df, "5min", 5))
    m15 = indicators(candles(df, "15min", 15))
    h1 = indicators(candles(df, "1h", 60))
    m5["rsi14"] = rsi(m5.bid_close)
    prev_close = m5.bid_close.shift()
    tr = pd.concat([(m5.bid_high - m5.bid_low),
                    (m5.bid_high - prev_close).abs(),
                    (m5.bid_low - prev_close).abs()], axis=1).max(axis=1)
    m5["atr14"] = tr.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    # At t, M5 bar [t,t+5m) has closed. M15/H1 context must have closed by t+5m too.
    m5["decision_utc"] = m5.index + pd.Timedelta(minutes=5)
    for frame, step, prefix in [(m15, "15min", "m15"), (h1, "1h", "h1")]:
        frame = frame[["ema20", "ema50"]].copy()
        frame["available_utc"] = frame.index + pd.Timedelta(step)
        m5 = pd.merge_asof(m5.sort_values("decision_utc"),
                           frame.rename(columns={"ema20": prefix+"_fast", "ema50": prefix+"_slow"})
                                .sort_values("available_utc"),
                           left_on="decision_utc", right_on="available_utc",
                           direction="backward")
    buy = ((m5.ema20 > m5.ema50) & (m5.m15_fast > m5.m15_slow) &
           (m5.h1_fast > m5.h1_slow) &
           (m5.bid_low <= m5.ema20) & (m5.bid_close > m5.ema20) &
           (m5.bid_close > m5.bid_open) & m5.rsi14.between(52, 70))
    sell = ((m5.ema20 < m5.ema50) & (m5.m15_fast < m5.m15_slow) &
            (m5.h1_fast < m5.h1_slow) &
            (m5.bid_high >= m5.ema20) & (m5.bid_close < m5.ema20) &
            (m5.bid_close < m5.bid_open) & m5.rsi14.between(30, 48))
    m5["signal"] = np.select([buy, sell], [1, -1], default=0)
    return m5.dropna(subset=["atr14"]).set_index("decision_utc")[["signal", "atr14"]]

def run(df, signals, commission, slip, initial, fx, risk_pct):
    equity = initial
    peak = initial
    day = None
    day_start = initial
    blocked = False
    halted = False
    position = None
    trades = []
    max_dd = 0.
    rejected_minlot = 0
    rejected_spread = 0
    rejected_dd = 0
    missing_m1 = int(((df.index.to_series().diff() > pd.Timedelta(minutes=1)).sum()))
    for ts, bopen, bhigh, blow, bclose, aopen, ahigh, alow, aclose in zip(
        df.index, df.bid_open, df.bid_high, df.bid_low, df.bid_close,
        df.ask_open, df.ask_high, df.ask_low, df.ask_close):
        d = ts.date()
        if d != day:
            day = d
            day_start = equity
            blocked = False
        if position is not None:
            p = position
            # Conservative intrabar ambiguity: stop checked before take profit.
            if p["direction"] == 1:
                hit_stop, hit_take = blow <= p["sl"], bhigh >= p["tp"]
            else:
                hit_stop, hit_take = ahigh >= p["sl"], alow <= p["tp"]
            if hit_stop or hit_take:
                exit_price = p["sl"] if hit_stop else p["tp"]
                exit_price -= slip * p["direction"]
                pnl_usd = (exit_price - p["entry"]) * p["direction"] * p["lots"] * 100
                pnl_usd -= commission * p["lots"] * 2
                pnl = pnl_usd * fx
                equity += pnl
                trades.append({"entry_utc": p["time"].isoformat(), "exit_utc": ts.isoformat(),
                               "direction": p["direction"], "lots": p["lots"],
                               "pnl_idr": round(pnl, 2), "reason": "sl" if hit_stop else "tp"})
                position = None
                peak = max(peak, equity)
            else:
                # Floating equity estimate at minute close for drawdown lock.
                mark = bclose if p["direction"] == 1 else aclose
                floating = (mark - p["entry"]) * p["direction"] * p["lots"] * 100 * fx
                max_dd = max(max_dd, 1 - (equity + floating) / peak)
        max_dd = max(max_dd, 1 - equity / peak)
        if equity <= initial * .90 or max_dd >= .10:
            halted = True
        if equity <= day_start * .97:
            blocked = True
        if position is not None or halted or blocked:
            if blocked:
                rejected_dd += 1
            continue
        # Only use signal from the just-completed M5 candle.
        if ts not in signals.index:
            continue
        s = signals.loc[ts]
        direction = int(s["signal"])
        if direction == 0:
            continue
        if not (8 <= ts.hour <= 20):
            continue
        spread = aopen - bopen
        if spread < 0 or spread > .50:
            rejected_spread += 1
            continue
        entry = (aopen if direction == 1 else bopen) + direction * slip
        dist = 1.5 * float(s["atr14"])
        if not math.isfinite(dist) or dist <= 0:
            continue
        # Round volume DOWN to 0.01 lot; 1 lot = 100 oz (assumption).
        per_lot_loss_idr = (dist + slip) * 100 * fx + commission * 2 * fx
        lots = math.floor(((equity * risk_pct) / per_lot_loss_idr) * 100 + 1e-10) / 100
        if lots < .01:
            rejected_minlot += 1
            continue
        lots = min(lots, 100)
        position = {"time": ts, "entry": entry, "direction": direction,
                    "sl": entry - direction * dist,
                    "tp": entry + direction * 1.5 * dist, "lots": lots}
    wins = sum(t["pnl_idr"] > 0 for t in trades)
    gp = sum(max(0, t["pnl_idr"]) for t in trades)
    gl = -sum(min(0, t["pnl_idr"]) for t in trades)
    return {"initial_equity_idr": initial, "closed_equity_idr": round(equity, 2),
            "net_closed_pnl_idr": round(equity-initial, 2),
            "trades": len(trades), "win_rate": wins/len(trades) if trades else None,
            "profit_factor": gp/gl if gl else None, "max_equity_drawdown_estimate": max_dd,
            "halted_by_total_dd": halted, "minlot_rejections": rejected_minlot,
            "spread_rejections": rejected_spread, "missing_m1_intervals": missing_m1,
            "open_position_unrealized": position is not None,
            "technical_only_historical_news_not_applied": True,
            "break_even_and_trailing_not_implemented": True,
            "M1_intrabar_order_unknown_stop_first": True,
            "broker_margin_swap_news_contract_fx_and_tick_parity_unverified": True,
            "model": "EMA20/50 M5+M15+H1 RSI14 ATR14 1.5ATR SL 1.5RR",
            "not_equivalent_to_mt5_ea": True}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("inputs", nargs="+", type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--start", required=True)
    p.add_argument("--end", required=True)
    p.add_argument("--commission-per-lot-side-usd", required=True, type=float)
    p.add_argument("--slippage-usd-per-oz", required=True, type=float)
    p.add_argument("--technical-only-no-news", action="store_true")
    a = p.parse_args()
    if not a.technical_only_no_news:
        p.error("Historical USD news filter unavailable; explicit technical-only flag required")
    if a.commission_per_lot_side_usd < 0 or a.slippage_usd_per_oz < 0:
        p.error("Costs must be nonnegative")
    df = pd.concat([pd.read_parquet(x) for x in a.inputs]).sort_index()
    if df.index.has_duplicates or df.empty or df.index.tz is None:
        raise ValueError("Unsorted/duplicate/empty/non-UTC input")
    if not df.index.is_monotonic_increasing or df.index.min() < pd.Timestamp("2021-12-25",tz="UTC") or df.index.max() >= pd.Timestamp("2026-12-25",tz="UTC"):
        raise ValueError("Period validation failed")
    if (df.ask_open < df.bid_open).any():
        raise ValueError("Crossed prices")
    start = pd.Timestamp(a.start, tz="UTC")
    end = pd.Timestamp(a.end, tz="UTC")
    if not start < end or start < pd.Timestamp("2021-12-25",tz="UTC") or end > pd.Timestamp("2026-12-25",tz="UTC"):
        raise ValueError("Invalid research window")
    # Slice BEFORE indicator construction to prohibit training from seeing validation/holdout bars.
    df = df.loc[(df.index >= start) & (df.index < end)]
    if len(df) < 1000:
        raise ValueError("Insufficient window data")
    signals = build_signals(df)
    result = run(df, signals, a.commission_per_lot_side_usd, a.slippage_usd_per_oz,
                 6000000., 18000., .01)
    result.update({"bars_m1": len(df), "signals_m5": int((signals.signal != 0).sum()),
                   "first_utc": df.index[0].isoformat(), "last_utc": df.index[-1].isoformat(),
                   "data_source": "Dukascopy M1 bid/ask; no ticks",
                   "research_window_start": a.start, "research_window_end_exclusive": a.end,
                   "commission_usd_per_lot_side": a.commission_per_lot_side_usd,
                   "slippage_usd_per_oz": a.slippage_usd_per_oz})
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print("DUKASCOPY_RESEARCH_BACKTEST", json.dumps(result, sort_keys=True))
if __name__ == "__main__":
    main()
