#!/usr/bin/env python3
"""Read-only structural audit of uploaded V5.7 source; NOT a compiler or backtest."""
import argparse
import hashlib
import json
import pathlib
import re

CHECKS = {
    "strict": r"#property\s+strict",
    "oncalculate": r"int\s+OnCalculate\s*\(",
    "main_mtf": r"t5==t15\s*&&\s*t15==t30",
    "main_buy": r"momBuy\s*&&\s*BullReversal\(\)",
    "main_sell": r"momSell\s*&&\s*BearReversal\(\)",
    "counter": r"bool\s+counterBuy\s*=",
    "alternative": r"bool\s+TryAlternativeEntry\s*\(",
    "early": r"bool\s+EarlyEntryCondition\s*\(",
    "zone": r"void\s+Activate\s*\(",
    "missed": r"void\s+MonitorMissedEntry\s*\(",
    "close_bar": r"iTime\(_Symbol\s*,\s*PERIOD_M5\s*,\s*1\)",
}
def audit(path):
    raw = path.read_bytes()
    txt = raw.decode("utf-8-sig")
    checks = {name: bool(re.search(pattern, txt)) for name, pattern in CHECKS.items()}
    checks["is_indicator"] = "#property indicator_chart_window" in txt
    checks["not_ea_execution"] = not bool(re.search(r"\b(CTrade|OrderSend|PositionOpen)\b", txt))
    # This is diagnostic; a populated signal buffer requires real code review.
    buffer_assignments = re.findall(r"\b(?:BuyBuffer|SellBuffer)\s*\[[^\]]+\]\s*=\s*([^;]+)", txt)
    warnings = []
    if buffer_assignments and all("EMPTY_VALUE" in x for x in buffer_assignments):
        warnings.append("BUY/SELL indicator buffers appear not to contain historical signals")
    if "lastM5Closed=m5time" in txt:
        warnings.append("single latest M5 bar processed; skipped bars require separate handling")
    if "Price(PERIOD_M5,1,0,barHigh)" in txt:
        warnings.append("missed/touch logic uses currently forming M5 candle")
    return {
        "file": str(path), "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": len(raw), "structural_checks": checks, "warnings": warnings,
        "status": "STATIC_AUDIT_ONLY_NOT_COMPILED_NOT_BACKTESTED",
    }

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=pathlib.Path)
    args = parser.parse_args()
    result = audit(args.source)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if all(result["structural_checks"].values()) else 2)
