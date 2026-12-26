# Publisher incident — 2026-12-26

Failed Strategy Lab run: https://github.com/ayabenz/mt5/actions/runs/51844506530

The `train` job completed, but `strategy_publish.py` failed when GitHub rejected a newly-created Git tree object at `POST /git/commits` with HTTP 422 `Tree SHA does not exist`. The failure was not caused by Quotum or signal quality.

Fix: use the GitHub Contents API `PUT /repos/ayabenz/mt5/contents/{path}` with base64-encoded verified reports, avoiding the problematic git-tree/commit pairing. Existing candidate files are never overwritten. A historical audit is verified before publication; unsafe or duplicate records fail closed.

A one-shot recovery job downloads the **original** hypothesis and completed training artifacts from run 51844506530. If generation 7 experiment #2 remains free it publishes the verified original report without re-running Python trading simulation. If the campaign has already advanced to #2 through concurrent research, it archives the original, independently verified record as a recovery-only file; that file is not counted as an experiment. The job never edits source EA or the production `main` branch. No force push.
