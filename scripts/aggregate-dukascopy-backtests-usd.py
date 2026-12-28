"""Six-year, non-optimized MT5 report aggregation.
Only sum additive metrics; never add profit factors, Sharpes or drawdowns.
"""
from __future__ import annotations
import argparse
import csv
import json
import math
from pathlib import Path

YEARS = range(2021, 2027)
KEYS = ("total_net_profit", "gross_profit", "gross_loss", "profit_factor",
        "expected_payoff", "recovery_factor", "sharpe_ratio",
        "equity_drawdown_relative", "balance_drawdown_relative", "total_trades", "total_deals")

def number(value):
    if value is None:
        return None
    text = str(value).strip()
    if "(" in text or ")" in text:
        return None
    text = text.replace("%", "").replace(" ", "")
    if text.count(",") and text.count("."):
        text = text.replace(",", "")
    elif text.count(","):
        tail = text.rsplit(",", 1)[-1]
        text = text.replace(",", "" if len(tail) == 3 else ".")
    try:
        n = float(text)
        return n if math.isfinite(n) else None
    except ValueError:
        return None

def maximal_equity_drawdown_pct(value):
    """Percentage printed beside MT5 Equity Drawdown Maximal (annual run)."""
    if value is None:
        return None
    import re
    match = re.search(r"\(([\d.,]+)\s*%\)", str(value))
    return number(match.group(1)) if match else None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    annual = []
    deals = []
    problems = []
    for year in YEARS:
        def load(kind):
            file = args.input / f"year-{year}-{kind}.json"
            if not file.is_file():
                raise FileNotFoundError(str(file))
            return json.loads(file.read_text(encoding="utf-8-sig"))
        try:
            status, metrics, extracted, cache = [load(k) for k in ("status", "metrics", "deals", "cache")]
        except (OSError, json.JSONDecodeError) as e:
            problems.append(f"{year}: missing or invalid annual report ({type(e).__name__})")
            continue
        valid = (
            int(status.get("year", -1)) == year and
            status.get("status") == "tester_report_with_nonzero_history" and
            status.get("symbol") == "XAUUSD_DUKASCOPY_M1" and
            status.get("model") == "M1_OHLC_1_no_observed_real_ticks" and
            status.get("risk_percent") == 1.0 and status.get("reward_risk") == 2.0 and
            status.get("daily_dd_percent") == 3.0 and status.get("maximum_dd_percent") == 10.0 and
            status.get("account_currency") == "USD" and
            int(status.get("processed_bars", 0)) > 0 and int(status.get("processed_ticks", 0)) > 0 and
            cache.get("verified_via_copyrates") is True and int(cache.get("year", -1)) == year and
            extracted.get("year") == year
        )
        if not valid:
            problems.append(f"{year}: inconsistent tester settings or history")
            continue
        raw = metrics.get("metrics", {})
        row = {"year": year, "bars": int(status["processed_bars"]),
               "ticks": int(status["processed_ticks"]),
               "transactions_extracted": len(extracted.get("deals", [])),
               "transaction_table_found": extracted.get("deal_section_found") is True}
        row["history_quality"] = raw.get("history_quality")
        row["mt5_equity_drawdown_maximal_pct"] = maximal_equity_drawdown_pct(raw.get("equity_drawdown_maximal"))
        if row["mt5_equity_drawdown_maximal_pct"] is not None and row["mt5_equity_drawdown_maximal_pct"] > 10.0:
            problems.append(f"{year}: MT5 Equity Drawdown Maximal {row['mt5_equity_drawdown_maximal_pct']:.2f}% exceeds 10% baseline risk limit")
        for key in KEYS:
            row[key] = number(raw.get(key))
        if number(row["history_quality"]) is None or number(row["history_quality"]) <= 0:
            problems.append(f"{year}: History Quality 0% or unavailable; not performance-grade")
        if row["total_trades"] is None:
            row["total_trades"] = int(status["total_trades"])
        if row["total_deals"] is None:
            row["total_deals"] = int(status["total_deals"])
        annual.append(row)
        if not row["transaction_table_found"] and row["total_trades"] > 0:
            problems.append(f"{year}: deal-table extraction unavailable despite nonzero trade count")
        for transaction in extracted.get("deals", []):
            # Whitelist strictly; no account identifiers, comments, raw HTML or ticket IDs.
            record = {"year": year}
            record.update({k: transaction.get(k) for k in
                           ("time", "type", "direction", "volume", "price", "commission", "swap", "profit")})
            deals.append(record)
    if len(annual) != 6:
        problems.append(f"Missing {6 - len(annual)} usable annual reports")
    def aggregate_sum(field):
        values = [r[field] for r in annual]
        return sum(values) if len(values) == 6 and all(v is not None for v in values) else None
    gp, gl = aggregate_sum("gross_profit"), aggregate_sum("gross_loss")
    overall = {
        "net_profit_usd": aggregate_sum("total_net_profit"),
        "gross_profit_usd": gp, "gross_loss_usd": gl,
        "profit_factor": gp / abs(gl) if gp is not None and gl is not None and gl < 0 else None,
        "total_trades": aggregate_sum("total_trades"),
        "total_deals": aggregate_sum("total_deals"),
        "expected_payoff_usd": None,
        "max_equity_drawdown_combined": None,
        "sharpe_combined": None,
        "recovery_factor_combined": None,
    }
    if overall["net_profit_usd"] is not None and overall["total_trades"]:
        overall["expected_payoff_usd"] = overall["net_profit_usd"] / overall["total_trades"]
    # Annual period ending balances aren't linked: no stitched equity curve is available.
    result = {
        "schema_version": 1, "status": "complete_annual_summaries" if len(annual) == 6 else "incomplete",
        "strategy": "XAUUSD_Scalper_V1", "years": list(YEARS),
        "data": "Dukascopy observed M1 bid/ask OHLC; tester M1 OHLC model, NOT real ticks",
        "test_design": "six independent USD 1000 annual tests; each resets deposit and drawdown accounting",
        "training_validation_holdout_mixed": True,
        "not_one_continuous_equity_curve": True,
        "news_filter_historical_unavailable": True,
        "per_year": annual, "aggregate": overall,
        "sanitized_deal_rows": len(deals), "warnings": problems,
        "performance_validated": False,
        "account_currency": "USD", "simulated_initial_deposit_usd_per_year": 1000,
        "independent_trials_only": True,
    }
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "summary.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    with (args.output / "deals.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=("year", "time", "type", "direction", "volume", "price", "commission", "swap", "profit"))
        writer.writeheader()
        writer.writerows(deals)
    with (args.output / "annual.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=("year", "bars", "ticks", "total_trades", "total_deals", "total_net_profit", "profit_factor", "sharpe_ratio", "equity_drawdown_relative", "mt5_equity_drawdown_maximal_pct", "transactions_extracted", "transaction_table_found"))
        writer.writeheader()
        writer.writerows([{k: r.get(k) for k in writer.fieldnames} for r in annual])
    lines = ["# Dukascopy XAUUSD M5 — Six independent annual MT5 tests", "",
             "Source: Dukascopy M1 bid/ask OHLC. Model: MT5 1-minute OHLC, **not real ticks**.",
             "Baseline: EA XAUUSD_Scalper_V1; 1% risk, RR 2, daily DD 3%, max DD 10%; deposit USD 1,000, leverage 1:1000.",
             "News filter not historically verified; tests explicitly use AllowTesterWithoutNews=true.", "",
             "| Year | Bars | Tester ticks | Trades | Net profit (USD) | Profit factor | MT5 Equity DD Maximal (%) |",
             "|---|---:|---:|---:|---:|---:|---|"]
    by_year = {r["year"]: r for r in annual}
    for year in YEARS:
        r = by_year.get(year)
        if r is None:
            lines.append(f"| {year} | N/A | N/A | N/A | N/A | N/A | Invalid tester report |")
            continue
        fmt = lambda x: "N/A" if x is None else f"{x:,.2f}"
        lines.append(f"| {r['year']} | {r['bars']:,} | {r['ticks']:,} | {fmt(r['total_trades'])} | {fmt(r['total_net_profit'])} | {fmt(r['profit_factor'])} | {r['mt5_equity_drawdown_maximal_pct'] if r['mt5_equity_drawdown_maximal_pct'] is not None else 'N/A'} |")
    lines += ["", f"Total trades across independent periods: {overall['total_trades'] if overall['total_trades'] is not None else 'N/A'}.",
              f"Sum of annual net profit in USD (independently reset deposits): {overall['net_profit_usd'] if overall['net_profit_usd'] is not None else 'N/A'}.",
              f"Gross-profit/gross-loss derived PF: {overall['profit_factor'] if overall['profit_factor'] is not None else 'N/A'}.",
              "", "**No combined Sharpe, maximum DD or recovery factor is claimed:** no stitched trade-level equity series.",
              "**Per-year evaluation is not a valid contiguous training/validation/holdout split.**",
              "", "## Warnings"]
    lines += ["- " + w for w in problems] or ["- None beyond limitations above."]
    (args.output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"DUKA_AGGREGATE completed_years={len(annual)} deals_extracted={len(deals)} warnings={len(problems)}")
    if len(annual) != 6:
        raise SystemExit("Six annual reports required; summary generated but marked incomplete")

if __name__ == "__main__":
    main()
