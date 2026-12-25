#!/usr/bin/env python3
"""Contract regression tests for exact October replay removal."""
import gzip
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

script=Path(__file__).with_name("prepare-histdata-october-exact-dedup.py")
ORIGINAL=[
    "20231029 185959000,2000.100,2000.300,0",
    "20231029 190000000,2000.200,2000.400,0",
    "20231029 193000000,2000.300,2000.500,0",
    "20231029 195959500,2000.400,2000.600,0",
]
REPLAY=ORIGINAL[1:]
AFTER=["20231029 200000000,2000.500,2000.700,0"]

def check(rows, expected_success):
    with tempfile.TemporaryDirectory() as temp:
        base=Path(temp)
        archive=base/"source.zip"
        with zipfile.ZipFile(archive,"w") as z:
            z.writestr("HISTDATA_XAUUSD.csv",("\r\n".join(rows)+"\r\n").encode("ascii"))
        source_hash=hashlib.sha256(archive.read_bytes()).hexdigest()
        m=base/"manifest.json"
        m.write_text(json.dumps({"month":"202310","sha256":source_hash}))
        out=base/"converted.csv.gz"
        report=base/"report.json"
        result=subprocess.run([sys.executable,str(script),"--zip",str(archive),
              "--manifest",str(m),"--month","202310","--output",str(out),
              "--report",str(report)],capture_output=True,text=True)
        if expected_success:
            assert result.returncode==0,(result.stdout,result.stderr)
            record=json.loads(report.read_text())
            assert record["source_tick_rows"]==len(rows)
            assert record["retained_tick_rows"]==len(ORIGINAL)+len(AFTER)
            assert record["discarded_exact_duplicate_rows"]==3
            with gzip.open(out,"rt") as f:
                lines=f.read().splitlines()
            assert len(lines)==1+len(ORIGINAL)+len(AFTER)
            assert lines[1].startswith("2023.10.29 23:59:59")
            assert lines[-1].startswith("2023.10.30 01:00:00")
        else:
            assert result.returncode!=0,"Non-identical or missing replay was incorrectly accepted"
        assert hashlib.sha256(archive.read_bytes()).hexdigest()==source_hash

check(ORIGINAL+REPLAY+AFTER,True)
check(ORIGINAL+[REPLAY[0],REPLAY[1].replace("2000.300","2000.350"),REPLAY[2]]+AFTER,False)
check(ORIGINAL+[REPLAY[0],REPLAY[1]]+AFTER,False)
check(ORIGINAL+AFTER,False)
print("OCTOBER_DEDUP_SELFTEST_PASS")
