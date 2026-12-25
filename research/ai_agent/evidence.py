"""Collect bounded public CI metadata; never send raw logs or credentials."""
import json
import math
import subprocess
from pathlib import Path
from agent import ALLOWED
from diagnostics import collect_diagnostics
from log_signatures import fetch_signatures

METRICS = {"trades","net_profit","net_profit_usd","profit_factor","win_rate",
           "max_equity_drawdown_estimate","max_drawdown","expected_payoff",
           "recovery_factor","m5_signals_after_filter"}

def gh(*args):
    return subprocess.check_output(["gh", *args], timeout=90)

def collect():
    runs = []
    for workflow in sorted(ALLOWED):
        data = json.loads(gh("api", f"repos/ayabenz/mt5/actions/workflows/{workflow}/runs?branch=ea-ci&per_page=5"))
        for row in data["workflow_runs"]:
            if row["path"].split("@")[0] != ".github/workflows/"+workflow:
                continue
            runs.append({"id":row["id"],"workflow":workflow,"conclusion":row["conclusion"],
                         "attempt":row["run_attempt"],"status":row["status"]})
    return {"runs":runs, "scope":"training only; no validation or holdout",
            "metrics":[], "limitations":"No raw logs, no trade ledger, no verified performance metrics unless present below."}

def add_metrics(evidence):
    candidates = [r for r in evidence["runs"] if r["workflow"] == "dukascopy-v3-training.yml" and r["conclusion"] == "success"]
    if not candidates:
        return
    run = max(candidates, key=lambda r:r["id"])
    folder = Path("agent-input")
    folder.mkdir(exist_ok=True)
    try:
        gh("run","download",str(run["id"]),"--repo","ayabenz/mt5","--name",
           "dukascopy-v3-entry-minute-four-arm-audit","--dir",str(folder))
        p = folder/"training-four-arm-audit-v3.json"
        if not p.is_file() or p.stat().st_size > 20000000:
            return
        report = json.loads(p.read_text())
        if report.get("holdout_untouched") is not True or report.get("training_only_no_validation_evaluated") is not True:
            return
        for i, (name, arm) in enumerate(report["arms"].items()):
            if i >= 4:
                break
            values = {k:v for k,v in arm.items() if k in METRICS and type(v) in (int,float) and math.isfinite(v)}
            evidence["metrics"].append({"run_id":run["id"],"arm_index":i,"arm_name":name if name in {"baseline","volume_only","body_only","volume_body"} else "arm_"+str(i),"metrics":values})
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        print("Training artifact unavailable; metadata only")

if __name__ == "__main__":
    evidence = collect()
    add_metrics(evidence)
    try:
        evidence['failure_diagnostics'] = collect_diagnostics(evidence['runs'], lambda rid: json.loads(gh('api', f'repos/ayabenz/mt5/actions/runs/{rid}/jobs?per_page=30'))['jobs'], fetch_signatures)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        evidence['failure_diagnostics'] = []
        evidence['diagnostic_limitation'] = 'Job metadata unavailable'
    Path("agent-output").mkdir(exist_ok=True)
    Path("agent-output/evidence.json").write_text(json.dumps(evidence, allow_nan=False))
