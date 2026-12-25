# Custom AI research agent — phase 1

Endpoint: https://api.apisfreellm.com/v1/chat/completions; model free-ai; Bearer.
Set repository Actions secret AI_API_KEY and variable AI_ENABLED=true.
Default is disabled; push to ea-ci runs policy tests and evidence collection only.
The endpoint receives public run metadata and allowlisted numeric training summaries, not logs,
source code, broker credentials, Drive credentials, or holdout results. Provider trust and
retention policy must be checked by owner before enabling. No real orders, no code execution
from AI, no merge or strategy changes. One model request per run; no automatic retries.
A manually dispatched run may opt in to one failed allowlisted training run retry, only if it
is still the latest run and first attempt. This is not automatic debugging or strategy optimization.
GitHub manual dispatch and schedules require the workflow on default branch; no main change made.
For initial endpoint test after setting secret/variable, rerun the ea-ci push run or push
a reviewed change to the agent paths. Inspect the artifact custom-ai-research-decision.
No endpoint compatibility or profitability claim until verified. Next phase: sanitized diagnostic
logs, isolated patch proposals and deterministic validation, with review before merge.
