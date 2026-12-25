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
    # Bound stdout and timeout; subprocess stderr is suppressed.
    with subprocess.Popen(["gh","api",f"repos/ayabenz/mt5/actions/jobs/{job_id}/logs"],
                          stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as proc:
        try:
            raw,_=proc.communicate(timeout=30)
            if proc.returncode:
                return {"status":"unavailable","signatures":[]}
            return classify_log(raw)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()
            return {"status":"unavailable","signatures":[]}
