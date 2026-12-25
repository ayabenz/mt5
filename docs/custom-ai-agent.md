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

## Persistent memory (32k model)
MASTER_PROMPT.md and TASKS.json are human-controlled and read on every AI request. Issue #3 is the public persistent journal: one record per workflow run/attempt, including skipped and failed outcomes when the final job can run. The model sees latest eight compact records at most, current evidence and task registry, with omitted count. Input cap 22,000 UTF-8 bytes (conservative proxy, not exact tokens), output request 3,000 tokens. Required context is never truncated; fail closed. Journal job has issue write only, no API key or broker/Drive credentials. History is not sent in full or uploaded as an artifact. Do not post private data. Task status changes require human review; no automatic scope expansion. GitHub cancellation/outage may prevent journal publication; check Actions run if missing.

Phase 1.2: per-workflow run lookup (including in-progress status), deterministic historical retrieval (four recent plus up to four relevant older records), whole-archive outcome index, and context-audit artifact. This is lexical/task-ID retrieval, not embeddings or exhaustive hypothesis deduplication. Endpoint HTTP failures now report status only. No additional execution permissions.

Configuration diagnostics: config-audit.json records only activation classification and API key presence (boolean). Missing or disabled activation never calls the endpoint; invalid values or enabled without key fail closed. Activation is normalized for case and whitespace. Repository Actions variables and secrets must be visible to the planner job; environment-scoped settings are not automatically inherited. No secret values are logged or journaled.

AI-003 starts after verified endpoint run 51773100212. Configuration is checked before context construction; current audit takes precedence over older journal entries. CI diagnosis consumes fixed failure-stage categories and outcome metadata only, marks superseded runs, and does not retrieve raw logs or execute patches. The actual root cause and patch-generation phase remain pending.

AI-003b: fixed exception signatures are extracted locally from allowlisted historical failed job logs. Only fixed labels are exported. Controller agenda distinguishes active and superseded failures. Scope guard rejects known repetitive setup proposals when current config is ready and retries outside the current agenda; deterministic fallback is labeled controller-generated. This is a narrow rule-based guard, not full semantic validation. Raw model prose remains advisory. Log download has timeout and post-download size check (not a streaming memory cap).

Log retrieval fix: use gh run view --job <id> --log instead of gh api job logs, which failed to resolve the binary redirect on runner. Temporary local output only; maximum two MB processed; no raw log published.

## Review-only AI patch proposals
On ea-ci pushes with AI_ENABLED=true, the propose job consumes sanitized training diagnostics and requests a unified diff only when an allowlisted current failure is not superseded. AI code is **never executed or applied**. The independent publish-proposal job holds write permission but no AI/broker/Drive credentials; it writes a markdown proposal on ai-proposal/<run_id> and attempts a DRAFT PR targeting ea-ci. Repository policy may forbid workflow-created PRs; this is unverified until a real qualifying failure. No direct edit to existing code, no main merge, no real trading. Branch creation and PR are only attempted if validated model output recommends a patch. Reviewer must independently apply and validate changes.

The journal now waits for proposal/publisher job results and records proposal action and target (never the diff body). Unit tests specifically cover valid unified diff header handling.

## Conservative training performance gate
Numerical targets PF>=1.5, 300 trades and DD<=10% are assessed against the immutable baseline. All arms remain NOT APPROVED regardless of numeric results because cost/news/tick/OOS proof is absent. It is a diagnostic gate, not a deployment or strategy promotion mechanism; artifact performance-audit.json and journal record preserve the result. Missing/nonfinite metrics fail closed.

## Scheduled operation deployment gate
custom-ai-scheduler.yml is staged on ea-ci, not active on main. Native schedule requires workflow file on default branch, and workflow_dispatch of custom-ai-agent.yml may also require its default-branch definition. Before enabling, review and deploy both definitions plus dependencies through a dedicated PR to main. This task does not grant authority to merge main. Default cadence one dispatch daily (00:13 UTC); no live trading or automatically authorized retries. If the repo cannot enable Actions write or workflow-created PRs, planner output remains available via artifacts and journal.

## Duplicate-run suppression
The controller hashes current allowlisted training evidence and compares it with successful journaled model calls at the exact same ea-ci source SHA. When identical, both the model and proposal jobs skip and a new journal record still captures the execution; a changed commit, new training evidence or previously failed model invocation permits reevaluation. This reduces token usage but does not guarantee all data-dependent updates are seen beyond the allowlisted evidence.

## Isolated source patch draft PR (AI-003)
When an active allowlisted failure yields a valid single-file unified diff, the publisher now checks applicability with git apply in a temporary directory, parses resulting Python source without executing it, rejects newly introduced high-risk imports, verifies pinned ea-ci SHA and prepares a **DRAFT PR** containing the modified Python research file plus the review document. No EA/MQL5 source, workflows, master prompt or risk configuration is eligible. No code from the model runs in privileged job. A human must review and separately validate/backtest before merging the development PR. The full real API/PR path remains untested until a qualifying failure; mock tests verify exact payload paths and draft base.

## Verified 2026-12-25 milestones
Run 51773850779: fixed log-signature extraction. Run 51774184500: CI planner + proposal + journal + baseline performance gate pass. Run 51774452355: freshness gate tests pass. Run 51774699183: isolated source-patch staging unit tests and full enabled planner/proposal/journal pass; no_change outcome expected since all target failed runs were superseded. Draft PR #4 contains only two default-branch workflow definitions, remains unmerged. Trading strategy remains unapproved and AI cannot autonomously merge or enter live trading.

## Event-driven autonomous research orchestration (review pending)
A new idempotent gate fingerprints the newest completed/developing workflow runs and approved controller SHA. It records an attempt even when the planner fails; unchanged evidence is skipped, avoiding endless retries and token consumption. New training workflow completions trigger research immediately once a reviewed default-branch workflow is deployed, plus a 15-minute fallback watchdog. No raw logs or data secrets are included in the fingerprint. Automated CI patch proposals can create isolated draft PRs; a human still reviews merges. Tasks without implementable approved actions remain blocked, not silently promoted. The main scheduler must use the reviewed pinned SHA, never mutable ea-ci code.

## Training continuation uses existing push triggers
The reviewed existing dukascopy-v3-training.yml in ea-ci already runs automatically on pushes affecting its allowlisted V3 simulator, study or tests. On completion, the default-branch event-driven autopilot (after approved deployment) receives workflow_run and continues diagnosis and reporting. No workflow_dispatch call is made to a training workflow absent from the default branch. There is no automatic merge; new strategies/patches require review.

## Deterministic focus advancement (without self-authorizing edits)
The latest controller prioritizes active CI failures (AI-003); otherwise, when baseline training metrics exist but none is approved, it moves the invocation's research focus to AI-004 (training-only evidence-led hypothesis). This is runtime focus, not an unreviewed status mutation in TASKS.json or a claim of task completion. Model remains limited to proposals and reviewed patch PRs. When no evidence is available, it stops and describes the missing artifact. Unit tests enforce priority and nonmutation.

## Automatic training ledger examination
The agent runs a fail-closed, read-only training ledger audit on the frozen four-arm Dukascopy V3 artifact: ledger reconciliation, net/mean trade PnL, longest losing streak, exit reasons, per-year aggregates, and fixed-seed descriptive IID bootstrap interval. Invalid/out-of-period data stops the audit, missing artifacts produce unavailable status; no trading approval or candidate selection is implied. Current model context and journal receive the bounded analysis for the next evidence-based hypothesis.

## PR-free direct repairs on ea-ci
For an unsuperseded current CI failure affecting one allowlisted Python research module only, model may suggest a single bounded diff. A separate read-only no-secret validation job stages the exact patch and runs the Dukascopy Python regression suite. A separate write-only publisher revalidates patch applicability and digest, checks GitHub branch SHA against source, and updates **ea-ci** using a non-force Git ref update. It never modifies main, EA source, workflows, risk controls, tests or the untouched holdout. No PR is created. Validation failure or a moved branch means no write. This is not an autonomous trading strategy editor and no model code runs in a credentialed job.

## Autonomous research focus after healthy CI
The controller no longer loops over superseded AI-003 failures. When all observed frozen training trades occur in 2023, it prioritizes a *coverage investigation*, not premature parameter tuning; absent trades are not asserted to be absent source data. Direct commits to ea-ci remain available solely for validated allowlisted research CI repairs. No PR generation, no trading or risk-limit changes. The model cannot authorize new experiments merely by prose.

## Continuous-risk-halt attribution
The frozen V3 simulator intentionally stops opening trades permanently after total equity drawdown >=10%, including subsequent training calendar years. Consequently, the old 2023-only trade ledger may reflect an early total-DD halt, not absent 2024/25 market data or signals. The unchanged training simulator now emits per-year raw M1 bar counts, unfiltered M5 signal counts, per-arm signal counts, total-DD halt flags and any existing halt event UTC time. The read-only trade auditor records those fields; no risk reset or limit removal is performed in the baseline. These diagnostics require a fresh training-only V3 workflow run; do not extrapolate results until the report exists.

## Bounded model-context compression
Complete registry, evidence and journal records remain archived; model input contains only bounded deterministic summaries, preserving per-year signal/trade counts and total-equity drawdown halt flags. Original oversized evidence fails closed and retrieved journal excerpts are trimmed under the 22 KB budget. Focus in published journals now considers trade audit, not only performance metrics.

## API failure resilience and circuit breaker
The GitHub-hosted model client retries only temporary HTTP 429/5xx or network errors, at most 3 requests per eligible event. Retry intervals are 30 then 60 seconds and respect the server Retry-After value when the wait fits a bounded 60-second in-job threshold. Longer waits are persisted to the GitHub Issue #3 execution journal as sanitized `api_health` (category, attempts, cooldown UTC, no credential or response text), up to 24 hours. HTTP 401/403 cause a nonretryable authentication cooldown; HTTP 402/explicit quota-class errors use a separate quota cooldown. Malformed model output cannot authorize execution. During cooldown, planner records a skipped model call, and preapproved training studies can proceed via deterministic catalog selection. An endpoint success clears previous cooldown; the recurring watchdog will re-evaluate only when source evidence or bounded pending studies allow it. The controller cannot use fallback to generate or apply arbitrary MQL5 strategy edits, disable protective risk limits, or trade live.
