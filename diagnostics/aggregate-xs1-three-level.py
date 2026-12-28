"""Four-year XS1 read-only signal-funnel analysis.
Aggregate counts only; no raw log, broker identity or order identifiers.
"""
import argparse
import csv
import json
from pathlib import Path

YEARS = (2023, 2024, 2025, 2026)
STAGE_KEYS = ("bar","indicators_unavailable","ready","bull_trend","bear_trend",
"buy_pullback","sell_pullback","buy_candle","sell_candle","buy_rsi","sell_rsi",
"raw_buy","raw_sell","buy_session_pass","sell_session_pass","buy_spread_pass",
"sell_spread_pass","buy_position_pass","sell_position_pass","buy_news_pass",
"sell_news_pass","buy_risk_pass","sell_risk_pass","exit_sl","exit_tp","exit_other",
"exit_profit","exit_loss","exit_flat")
GATE_KEYS = ("bars","invalid_quote","risk_lock","session","spread","position","news",
"no_signal","buy_signal","sell_signal","bad_prices","lot","order_failed",
"order_accepted","lot_volume_spec","lot_calc_profit","lot_min_risk","lot_margin")
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    rows=[]
    missing=[]
    for year in YEARS:
        f=a.input/f"signal-analysis-{year}.json"
        if not f.exists():
            missing.append(str(year))
            continue
        d=json.loads(f.read_text(encoding="utf-8-sig"))
        x,y=d["raw_signal_stage"],d["first_blocker_and_orders"]
        if d["year"]!=year or any(k not in x for k in STAGE_KEYS) or any(k not in y for k in GATE_KEYS):
            raise SystemExit(f"Invalid raw counters {year}")
        if int(x["bar"])!=int(y["bars"]) or int(x["raw_buy"])+int(x["raw_sell"]) < int(y["order_accepted"]):
            raise SystemExit(f"Signal accounting mismatch {year}")
        rows.append(d)
    summary={"status":"complete" if len(rows)==4 else "incomplete",
             "years":[r["year"] for r in rows],"missing":missing,
             "data_model":"M1 OHLC simulated ticks, NOT real Dukascopy ticks",
             "raw_candidate_definition":"EMA20/50 M5 M15 H1 alignment, M5 EMA20 pullback, bullish/bearish candle, RSI closed bar",
             "first_blocker_definition":"EA's original execution order: risk lock, session, spread, position, news, no signal, price, lot, order",
             "raw_counter_independent_of_filters":True,
             "tp1_tp2_implemented":False,
             "news_filter_historically_validated":False,
             "source_history_quality_verified":False,
             "validation":"diagnostic only",
             "per_year":[],"totals":{}}
    for r in rows:
        x,y=r["raw_signal_stage"],r["first_blocker_and_orders"]
        v={"year":r["year"],"tester_bars":r["tester_bars"],
           "raw_buy":int(x["raw_buy"]),"raw_sell":int(x["raw_sell"]),
           "raw_total":int(x["raw_buy"])+int(x["raw_sell"]),
           "accepted_orders":int(y["order_accepted"]),
           "no_signal":int(y["no_signal"]),"risk_lock":int(y["risk_lock"]),
           "session":int(y["session"]),"spread":int(y["spread"]),
           "position":int(y["position"]),"news":int(y["news"]),
           "lot":int(y["lot"]),"order_failed":int(y["order_failed"]),
           "exit_sl":int(x["exit_sl"]),"exit_tp":int(x["exit_tp"]),
           "exit_other":int(x["exit_other"])}
        summary["per_year"].append(v)
    for key in STAGE_KEYS:
        summary["totals"][key]=sum(int(r["raw_signal_stage"][key]) for r in rows)
    for key in GATE_KEYS:
        summary["totals"][key]=sum(int(r["first_blocker_and_orders"][key]) for r in rows)
    # Disambiguate collisions with stage 'bar' vs diag 'bars'.
    totals=summary["totals"]
    totals["raw_total"]=totals["raw_buy"]+totals["raw_sell"]
    totals["first_gate_rejections"]=sum(totals[key] for key in ("risk_lock","session","spread","position","news","no_signal","bad_prices","lot","order_failed"))
    summary["invariants"]={
        "first_gate_bars_match_analysis":totals["bar"]==totals["bars"],
        "raw_candidates_at_least_accepted":totals["raw_total"]>=totals["order_accepted"],
        "exit_reasons_sum":totals["exit_sl"]+totals["exit_tp"]+totals["exit_other"],
        "exit_positive":totals["exit_profit"],"exit_negative":totals["exit_loss"]}
    (a.output/"summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding="utf-8")
    with (a.output/"years.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(summary["per_year"][0].keys()) if rows else ("year",))
        w.writeheader();w.writerows(summary["per_year"])
    lines=["# XS1 — Analisis sinyal 3 tingkat, 2023–2026","",
           "Data: Dukascopy M1 bid/ask OHLC; MT5 tester generates 1-minute OHLC ticks (not observed real ticks).",
           "EA: original entry/exits and risk controls, read-only analyzer added to separate copy.",
           "Histori berita USD not verified; AllowTesterWithoutNews=true. History Quality from prior tests = 0%.",
           "",
           "## Tingkat 1 — sinyal sebelum filter",
           "",
           "| Tahun | Bar yang diuji | Raw BUY | Raw SELL | Total raw | Order diterima |",
           "|---|---:|---:|---:|---:|---:|"]
    for r in summary["per_year"]:
        lines.append(f"| {r['year']} | {r['tester_bars']:,} | {r['raw_buy']:,} | {r['raw_sell']:,} | {r['raw_total']:,} | {r['accepted_orders']:,} |")
    lines += ["",
           "Stage counts use already-closed candles for M5, M15, H1; raw signal is counted even when risk lock/session/spread blocks order.",
           "",
           "## Tingkat 2 — penyaringan berurutan pada kode EA","",
           "| Penolakan pertama | Jumlah bar |",
           "|---|---:|"]
    for name,key in (("Risk lock","risk_lock"),("Session","session"),("Spread","spread"),
                     ("Existing position","position"),("News","news"),("No signal","no_signal"),
                     ("Invalid order prices","bad_prices"),("Lot/risk/margin","lot"),("Broker order error","order_failed")):
        lines.append(f"| {name} | {totals[key]:,} |")
    lines += ["","**Note:** first-blocker counters cover all new bars, not only raw signals. Parallel *_pass counts are independent tests and must not be subtracted as a funnel.",
              "",
              "## Tingkat 3 — eksekusi dan exit","",
              f"Order accepted: **{totals['order_accepted']:,}**.",
              f"MT5 stop-loss exit deals: **{totals['exit_sl']:,}**.",
              f"MT5 take-profit exit deals: **{totals['exit_tp']:,}**.",
              f"Other exit deals: **{totals['exit_other']:,}**.",
              "TP1/TP2 stages do not exist in current EA; TP is a single 2R order target.",
              "Stop-loss deals can include break-even/trailing modified stops, not necessarily loss at original stop.",
              "Deal counts need not equal initial entries due to partial closures and netting semantics.",
              "",
              "## Important limitations",
              "",
              "History Quality and spread/commission fidelity remain insufficient to claim live-trading performance.",
              "The total across years resets deposit and drawdown per year; not a continuous equity curve."]
    if missing:lines+=["",f"Missing years: {', '.join(missing)}."]
    (a.output/"report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(f"XS1_LEVELS_SUMMARY years={len(rows)} raw={totals['raw_total']} accepted={totals['order_accepted']} SL={totals['exit_sl']} TP={totals['exit_tp']} other={totals['exit_other']}")
    if missing:raise SystemExit("Incomplete four-year three-level analysis")
if __name__=="__main__":main()
