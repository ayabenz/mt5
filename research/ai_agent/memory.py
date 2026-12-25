"""Persistent journal: public GitHub issue #3, no secrets, bounded model context."""
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = Path("agent-output")
ISSUE = "repos/ayabenz/mt5/issues/3/comments"
MARKER = "AI_AGENT_JOURNAL_V1\n"
# Conservative UTF-8 bytes proxy, not a provider tokenizer.
INPUT_BYTES = 22000
OUTPUT_TOKENS = 3000

def compact(records):
    result = []
    for r in records[-8:]:
        d = r.get("decision") or {}
        result.append({"run_id":r.get("run_id"),"attempt":r.get("attempt"),
                       "sha":r.get("sha"),"outcomes":r.get("outcomes"),
                       "active_task":r.get("active_task"),
                       "decision":{k:(v[:450] if isinstance(v,str) else v)
                                   for k,v in d.items() if k in
                                   {"action","run_id","diagnosis","hypothesis","next_test"}}})
    return result

def build_context(evidence, records):
    prompt = (ROOT/"MASTER_PROMPT.md").read_text()
    tasks = json.loads((ROOT/"TASKS.json").read_text())
    recent = compact(records)
    while True:
        context = {"tasks":tasks,"current_evidence":evidence,"recent_journal":recent,
                   "journal_total":len(records),"journal_omitted":len(records)-len(recent)}
        payload = json.dumps(context, ensure_ascii=True, allow_nan=False)
        if len(prompt.encode())+len(payload.encode()) <= INPUT_BYTES:
            return prompt, context
        if not recent:
            raise ValueError("Required context exceeds budget")
        recent.pop(0)

def load_records():
    raw = subprocess.check_output(["gh","api","--paginate","--slurp",ISSUE+"?per_page=100"],timeout=90)
    pages = json.loads(raw)
    records = {}
    for page in pages:
        for c in page:
            body = c.get("body","")
            if c.get("user",{}).get("login") != "github-actions[bot]" or not body.startswith(MARKER):
                continue
            try:
                r = json.loads(body[len(MARKER):])
                if type(r["run_id"]) is int and type(r["attempt"]) is int:
                    records[(r["run_id"],r["attempt"])] = r
            except (ValueError, KeyError, TypeError):
                continue
    return list(records.values())

def read_json(path):
    return json.loads(path.read_text()) if path.is_file() else None

def prepare():
    OUT.mkdir(exist_ok=True)
    records = load_records()
    (OUT/"journal-history.json").write_text(json.dumps(records,ensure_ascii=True))
    print("Journal records loaded:",len(records))

def publish():
    # Only controller outputs; never publish raw logs or credentials.
    tasks = json.loads((ROOT/"TASKS.json").read_text())
    record = {"run_id":int(os.environ["GITHUB_RUN_ID"]),
              "attempt":int(os.environ["GITHUB_RUN_ATTEMPT"]),
              "sha":os.environ["GITHUB_SHA"],
              "active_task":tasks["active_task"],
              "task_snapshot":tasks,
              "planned":["policy tests","collect training evidence","read journal",
                         "query model if enabled","retry only if explicitly authorized"],
              "outcomes":{"planner":os.environ["PLANNER_RESULT"],
                          "retry":os.environ["RETRY_RESULT"],
                          "model_step":os.environ["MODEL_STEP"],
                          "policy_step":os.environ["POLICY_STEP"],
                          "evidence_step":os.environ["EVIDENCE_STEP"],
                          "memory_step":os.environ["MEMORY_STEP"],
                          "retry_step":os.environ["RETRY_STEP"]},
              "evidence":read_json(OUT/"evidence.json"),
              "decision":read_json(OUT/"decision.json"),
              "notes":"Decision is proposed work, not executed experiment. Retry success means dispatch only."}
    existing=load_records()
    if any(r["run_id"]==record["run_id"] and r["attempt"]==record["attempt"] for r in existing):
        print("Journal record already exists")
        return
    body=MARKER+json.dumps(record,ensure_ascii=True,allow_nan=False,indent=2)
    if len(body)>60000:
        raise ValueError("Journal record exceeds GitHub comment limit")
    subprocess.run(["gh","api","--method","POST",ISSUE,"--input","-"],
                   input=json.dumps({"body":body}).encode(),stdout=subprocess.DEVNULL,
                   check=True,timeout=60)
    print("Persistent journal appended")

if __name__=="__main__":
    import sys
    {"prepare":prepare,"publish":publish}[sys.argv[1]]()
