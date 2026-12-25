"""Collect only bounded CI job/step metadata, never raw logs or credentials."""
import re

# Fixed classifications; arbitrary job/step strings are never sent to the model.
PATTERNS = (
    ("source_snapshot", r"fetch|checkout|snapshot"),
    ("dependency_setup", r"install|dependencies|setup"),
    ("unit_tests", r"unit test|regression|policy test"),
    ("dataset_verification", r"sha256|verify|reuse|archive"),
    ("tick_download", r"download.*tick"),
    ("trade_reconciliation", r"reconcil"),
    ("training_simulation", r"ablation|backtest|ledger|training"),
    ("artifact", r"artifact|upload"),
)
OUTCOMES = {"success","failure","cancelled","skipped","timed_out","action_required","neutral"}

def classify_step(name):
    for kind, pattern in PATTERNS:
        if re.search(pattern, str(name), re.I):
            return kind
    return "unclassified"

def summarize_jobs(jobs):
    result = []
    for job in jobs[:8]:
        if job.get("conclusion") not in {"failure","timed_out","cancelled"}:
            continue
        steps=[]
        for s in job.get("steps",[])[:40]:
            outcome=s.get("conclusion")
            if outcome in OUTCOMES:
                steps.append({"number":s["number"],"category":classify_step(s.get("name","")),
                              "outcome":outcome})
        result.append({"job_id":job["id"],"outcome":job["conclusion"],"steps":steps})
    return result

def collect_diagnostics(runs, fetch_jobs):
    reports=[]
    for workflow in sorted({r["workflow"] for r in runs}):
        group=[r for r in runs if r["workflow"]==workflow]
        latest=max(group,key=lambda r:r["id"])
        failed=[r for r in group if r.get("conclusion")=="failure"]
        if not failed:
            continue
        run=max(failed,key=lambda r:r["id"])
        reports.append({"run_id":run["id"],"workflow":workflow,
                        "superseded":run["id"]!=latest["id"],
                        "jobs":summarize_jobs(fetch_jobs(run["id"])),
                        "limitation":"Step categories identify failure stage, not root cause; no raw logs."})
    return reports
