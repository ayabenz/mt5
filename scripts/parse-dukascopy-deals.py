"""Extract *only* allowlisted MT5 closed-deal fields from the local tester HTML.
No raw reports, account details, deal tickets or comments are exported.
If the HTML deal structure is not recognized, return an explicit unavailable status.
"""
from __future__ import annotations
import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path

ALLOWED = ("time", "type", "direction", "volume", "price", "commission", "swap", "profit")
NUM = re.compile(r"^[+-]?\d[\d,]*(?:\.\d+)?$")
TIME = re.compile(r"^\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2}$")
TYPE = {"buy", "sell", "balance", "credit", "charge", "correction"}
DIRECTION = {"in", "out", "in/out", "out by"}
class Tables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables, self.current_table, self.row, self.cell = [], None, None, None
    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.current_table = []
        elif self.current_table is not None:
            if tag == "tr": self.row = []
            elif tag in ("td", "th") and self.row is not None: self.cell = []
    def handle_data(self, data):
        if self.cell is not None: self.cell.append(data)
    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None and self.current_table is not None:
            if self.row: self.current_table.append(self.row)
            self.row = None
        elif tag == "table" and self.current_table is not None:
            self.tables.append(self.current_table)
            self.current_table = None

def deals(raw: str):
    parser = Tables()
    parser.feed(raw)
    for table in parser.tables:
        for idx, row in enumerate(table):
            headers = [x.lower().strip() for x in row]
            if not {"time", "type", "direction", "volume", "price", "profit"}.issubset(set(headers)):
                continue
            # Account/order/deal identifiers are deliberately discarded.
            positions = {name: headers.index(name) for name in ALLOWED if name in headers}
            transactions = []
            for cells in table[idx + 1:]:
                if len(cells) <= max(positions.values()):
                    continue
                item = {name: cells[i].strip() for name, i in positions.items()}
                if not TIME.fullmatch(item.get("time", "")):
                    continue
                typ = item.get("type", "").lower()
                direction = item.get("direction", "").lower()
                if typ not in TYPE or direction not in DIRECTION:
                    continue
                if not all(NUM.fullmatch(item.get(k, "0").replace(" ", "")) for k in ("volume", "price", "profit")):
                    continue
                record = {"time": item["time"], "type": typ, "direction": direction}
                for k in ("volume", "price", "profit", "commission", "swap"):
                    v = item.get(k, "0").replace(" ", "")
                    if not NUM.fullmatch(v):
                        record = None
                        break
                    record[k] = float(v.replace(",", ""))
                if record is not None:
                    transactions.append(record)
            return transactions, True
    return [], False

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--year", type=int, required=True)
    a = ap.parse_args()
    transactions, section = deals(a.report.read_text(encoding="utf-16", errors="replace") if a.report.read_bytes()[:2] in (b"\xff\xfe", b"\xfe\xff") else a.report.read_text(encoding="utf-8", errors="replace"))
    result = {"schema_version": 1, "year": a.year, "transaction_source": "mt5_tester_html_deals_table",
              "deal_section_found": section, "extraction_status": "parsed" if section else "unavailable",
              "deals": transactions, "closed_deal_rows": sum(x["direction"] in ("out", "out by") for x in transactions)}
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"DUKA_YEARLY_DEAL_EXTRACT year={a.year} section_found={section} rows={len(transactions)}")

if __name__ == "__main__":
    main()
