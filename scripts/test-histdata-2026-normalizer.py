#!/usr/bin/env python3
"""Unit test for bounded HistData 2026 monotonic repair (source ZIP preserved)."""
import gzip,hashlib,json,subprocess,sys,tempfile,zipfile
from pathlib import Path

normalizer=Path(__file__).parent/"prepare-histdata-mt5-utc.py"
def run(rows,should_pass):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        zip_path=root/"source.zip"
        with zipfile.ZipFile(zip_path,"w") as z:z.writestr("XAUUSD.csv",("\r\n".join(rows)+"\r\n").encode("ascii"))
        manifest={"month":"202606","sha256":hashlib.sha256(zip_path.read_bytes()).hexdigest()}
        (root/"manifest.json").write_text(json.dumps(manifest))
        cmd=[sys.executable,str(normalizer),"--month","202606","--zip",str(zip_path),
             "--manifest",str(root/"manifest.json"),"--output",str(root/"out.csv.gz"),
             "--report",str(root/"report.json"),"--allow-bounded-one-second-regressions"]
        p=subprocess.run(cmd,text=True,capture_output=True)
        if should_pass:
            assert p.returncode==0,(p.stdout,p.stderr)
            r=json.loads((root/"report.json").read_text())
            assert r["ticks"]==len(rows),r
            assert r["timestamp_corrected_rows"]==1 and r["maximum_timestamp_adjustment_ms"]==1000,r
            assert r["raw_adjacent_regressions"]==1,r
            assert r["source_order_preserved"] and not r["source_prices_modified"],r
            with gzip.open(root/"out.csv.gz","rt") as stream:
                output=stream.read().splitlines()
            assert len(output)==len(rows)+1
            assert output[2].split(",")[0]==output[3].split(",")[0],output
            assert "1921.20,1921.40" in output[3],output
        else:
            assert p.returncode!=0,"Unsafe >1s rollback passed unexpectedly"
        assert hashlib.sha256(zip_path.read_bytes()).hexdigest()==manifest["sha256"],"Source ZIP was modified"

run([
    "20260601 000000000,1921.00,1921.20,0",
    "20260601 000001000,1921.10,1921.30,0",
    "20260601 000000000,1921.20,1921.40,0",
    "20260601 000002000,1921.30,1921.50,0",
],True)
# Regression: a one-second raw source rollback at 19:00 local straddles 00:00 UTC.
# This must not be mistaken for a source-local day reset or >1s shift.
run([
    "20260601 185959000,1921.00,1921.20,0",
    "20260601 190000000,1921.10,1921.30,0",
    "20260601 185959000,1921.20,1921.40,0",
    "20260601 190001000,1921.30,1921.50,0",
],True)
run([
    "20260601 000000000,1921.00,1921.20,0",
    "20260601 000002000,1921.10,1921.30,0",
    "20260601 000000000,1921.20,1921.40,0",
],False)
print("HistData Jun-Nov 2026 bounded timestamp correction selftests: PASS")
