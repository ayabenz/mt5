"""Locally classify log exceptions. Never return raw log text or captured values."""
import re
import subprocess

MAX_LOG_BYTES = 2_000_000
SIGNATURES = {
    "assertion_failure": r"AssertionError:",
    "stop_take_mismatch": r"AssertionError: ['\"]stop['\"] != ['\"]take['\"]",
    "missing_file": r"FileNotFoundError:",
    "missing_training_audit": r"FileNotFoundError:[^\r\n]*output/training-four-arm-audit\.json",
    "syntax_error": r"(?:SyntaxError|IndentationError):",
    "missing_module": r"ModuleNotFoundError:",
    "permission_error": r"PermissionError:",
    "timeout_error": r"TimeoutError:",
    "connection_error": r"(?:ConnectionError|ConnectionResetError):",
}

def classify_log(raw):
    if len(raw)>MAX_LOG_BYTES:
        return {"status":"oversized","signatures":[]}
    text=raw.decode("utf-8",errors="replace")
    return {"status":"classified","signatures":[k for k,p in SIGNATURES.items() if re.search(p,text)]}

def fetch_signatures(job_id):
    if type(job_id) is not int or job_id<=0:
        raise ValueError("Invalid job id")
    # gh run view resolves the job-log redirect, unlike gh api on some runners.
    # Read a bounded chunk; kill immediately if oversized or stalled.
    command=["gh","run","view","--job",str(job_id),"--log","--repo","ayabenz/mt5"]
    try:
        import tempfile
        with tempfile.TemporaryFile() as output:
            proc=subprocess.Popen(command,stdout=output,stderr=subprocess.DEVNULL)
            try:
                proc.wait(timeout=40)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                return {"status":"unavailable","signatures":[]}
            if proc.returncode:
                return {"status":"unavailable","signatures":[]}
            if output.tell()>MAX_LOG_BYTES:
                return {"status":"oversized","signatures":[]}
            output.seek(0)
            return classify_log(output.read(MAX_LOG_BYTES+1))
    except OSError:
        return {"status":"unavailable","signatures":[]}
